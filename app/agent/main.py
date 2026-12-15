"""AgentCore entrypoint for DeskGraph.

Payload: {"prompt": "..."} starts or continues a chat. {"resume": {"approved": true|false}} answers a pending
cancel approval. The customer id is the `sub` of the bearer token, never a payload field.
"""

import os
from typing import Any

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from graph import build_agent
from identity import bearer_token, customer_id_from_token
from model.load import load_model

app = BedrockAgentCoreApp()

_checkpointer: Any = None


def get_checkpointer() -> Any:
    """AgentCore Memory when MEMORY_ID is set (deployed), otherwise in-process memory (local)."""
    global _checkpointer
    if _checkpointer is None:
        memory_id = os.environ.get("MEMORY_ID")
        if memory_id:
            from langgraph_checkpoint_aws import AgentCoreMemorySaver

            _checkpointer = AgentCoreMemorySaver(memory_id, region_name=os.environ.get("AWS_REGION", "us-east-1"))
        else:
            _checkpointer = InMemorySaver()
    return _checkpointer


def get_backend() -> Any:
    """Local only for now: DynamoDB table named by ORDERS_TABLE. The Gateway client replaces this in step 4."""
    table_name = os.environ.get("ORDERS_TABLE")
    if not table_name:
        raise RuntimeError("ORDERS_TABLE is not set; the Gateway backend is not written yet (step 4)")
    import boto3

    from backend import TableBackend

    return TableBackend(boto3.resource("dynamodb").Table(table_name))


async def run_turn(agent: Any, payload: dict[str, Any], thread_id: str, customer_id: str) -> dict[str, Any]:
    """Run one turn. Returns {"response": text} or {"interrupt": details} when approval is needed."""
    config = {"configurable": {"thread_id": thread_id, "actor_id": customer_id}}
    resume = payload.get("resume")
    if isinstance(resume, dict):
        agent_input: Any = Command(resume=resume)
    else:
        agent_input = {"messages": [{"role": "user", "content": payload["prompt"]}]}
    result = await agent.ainvoke(agent_input, config)
    pending = result.get("__interrupt__")
    if pending:
        return {"interrupt": pending[0].value}
    content = result["messages"][-1].content
    if isinstance(content, list):
        content = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return {"response": content}


@app.entrypoint
async def invoke(payload, context):
    if not isinstance(payload, dict):
        yield {"error": "payload must be a JSON object"}
        return
    prompt, resume = payload.get("prompt"), payload.get("resume")
    if not (isinstance(prompt, str) and prompt) and not isinstance(resume, dict):
        yield {"error": "payload needs a non-empty string 'prompt' or an object 'resume'"}
        return

    customer_id = customer_id_from_token(bearer_token(context))
    if not customer_id:
        yield {"error": "caller identity missing: a bearer token with a sub claim is required"}
        return

    agent = build_agent(load_model(), get_backend(), customer_id, get_checkpointer())
    thread_id = context.session_id or "default-session"
    yield await run_turn(agent, payload, thread_id, customer_id)


if __name__ == "__main__":
    app.run()
