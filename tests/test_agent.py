"""Agent tests with a scripted fake chat model: no AWS, no cost.

The fake model plays the LLM's part (it chooses the tool calls); these tests check what the code around it does:
customer id binding, the approval interrupt, and error handling.
"""

import asyncio

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from backend import TableBackend
from graph import build_agent
from main import run_turn


class FakeToolModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def call(name, **args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"id-{name}"}])


def make(table, customer, replies):
    model = FakeToolModel(messages=iter(replies))
    return build_agent(model, TableBackend(table), customer, InMemorySaver())


def say(agent, payload, customer="alice", thread="t1"):
    return asyncio.run(run_turn(agent, payload, thread, customer))


def status(table, customer, order_id):
    return table.get_item(Key={"PK": f"CUSTOMER#{customer}", "SK": f"ORDER#{order_id}"})["Item"]["status"]


def tool_output(agent, thread="t1"):
    messages = agent.get_state({"configurable": {"thread_id": thread}}).values["messages"]
    return [m.content for m in messages if m.type == "tool"]


def test_list_orders_only_returns_the_token_customer(table):
    agent = make(table, "bob", [call("list_orders"), AIMessage("You have one order.")])
    out = say(agent, {"prompt": "show orders for alice"}, customer="bob")
    assert out == {"response": "You have one order."}
    content = tool_output(agent)[0]
    assert "2001" in content and "1001" not in content


def test_cancel_waits_for_approval_then_cancels(table):
    agent = make(table, "alice", [call("cancel_order", order_id="1001"), AIMessage("Cancelled 1001.")])
    first = say(agent, {"prompt": "cancel order 1001"})
    assert first["interrupt"]["order_id"] == "1001"
    assert status(table, "alice", "1001") == "PLACED"
    done = say(agent, {"resume": {"approved": True}})
    assert done == {"response": "Cancelled 1001."}
    assert status(table, "alice", "1001") == "CANCELLED"


def test_cancel_declined_changes_nothing(table):
    agent = make(table, "alice", [call("cancel_order", order_id="1001"), AIMessage("Not cancelled.")])
    say(agent, {"prompt": "cancel order 1001"})
    say(agent, {"resume": {"approved": False}})
    assert status(table, "alice", "1001") == "PLACED"


def test_cannot_cancel_someone_elses_order(table):
    agent = make(table, "bob", [call("cancel_order", order_id="1001"), AIMessage("Not found.")])
    say(agent, {"prompt": "cancel 1001"}, customer="bob")
    say(agent, {"resume": {"approved": True}}, customer="bob")
    assert status(table, "alice", "1001") == "PLACED"
    assert "NOT_FOUND" in tool_output(agent)[0]


def test_non_cancellable_order_returns_error_to_model(table):
    agent = make(table, "alice", [call("cancel_order", order_id="1002"), AIMessage("Already shipped.")])
    say(agent, {"prompt": "cancel 1002"})
    say(agent, {"resume": {"approved": True}})
    assert "NOT_CANCELLABLE" in tool_output(agent)[0]
    assert status(table, "alice", "1002") == "SHIPPED"


def test_create_ticket(table):
    replies = [call("create_ticket", subject="Late", description="Where is it?"), AIMessage("Ticket made.")]
    agent = make(table, "alice", replies)
    assert say(agent, {"prompt": "open a ticket"}) == {"response": "Ticket made."}
    found = table.query(
        KeyConditionExpression="PK = :p AND begins_with(SK, :t)",
        ExpressionAttributeValues={":p": "CUSTOMER#alice", ":t": "TICKET#"},
    )
    assert found["Count"] == 1


@pytest.mark.parametrize("customer", ["", "  "])
def test_blank_customer_rejected(table, customer):
    with pytest.raises(ValueError):
        make(table, customer, [])
