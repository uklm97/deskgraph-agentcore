"""DeskGraph agent: a LangGraph tool-calling loop (model -> tools -> model) built with create_agent.

The model decides what the customer wants and which order they mean. Code only binds the customer id,
asks for approval through interrupt() inside the cancel tool, and turns backend errors into tool results.
"""

from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel

from order_tools import make_order_tools

SYSTEM_PROMPT = (
    "You are a friendly customer support agent for an online shop. Use the tools for every fact about orders; "
    "never guess. list_orders returns the customer's orders with created_at timestamps, in no promised order: read "
    "created_at yourself to find the first/oldest or latest/newest order, and tell the customer the order number. "
    "Only cancel an order when the customer clearly asks, and only the order they meant; if unsure, ask which order. "
    "cancel_order asks the customer to approve, so say what you are about to cancel. If a tool returns an error, "
    "explain it simply. You never need or ask for a customer id. Keep answers short."
)


def build_agent(model: BaseChatModel, backend: Any, customer_id: str, checkpointer: Any = None):
    """Build the agent for ONE customer. customer_id must come from the verified token."""
    return create_agent(
        model=model,
        tools=make_order_tools(backend, customer_id),
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )
