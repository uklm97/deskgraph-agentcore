"""Order tools bound to ONE customer id.

The customer id comes from the verified JWT `sub` (identity.py), never from the chat text or from the
model. No tool has a customer id argument, so the model cannot ask for another customer's data.
Deciding WHICH order the customer means (first, latest, by number) is the model's job: list_orders
returns every order with its created_at and the model reads it.
"""

from __future__ import annotations

from typing import Any

from langchain_core.tools import BaseTool, tool
from langgraph.types import interrupt

from backend import BackendError


def _error(error: BackendError) -> dict[str, str]:
    return {"error": error.code, "message": error.message}


def make_order_tools(backend: Any, customer_id: str) -> list[BaseTool]:
    if not isinstance(customer_id, str) or not customer_id.strip():
        raise ValueError("customer_id is required")

    @tool
    def list_orders() -> Any:
        """List all of the current customer's orders. Each order has order_id, status, created_at and total."""
        try:
            return backend.list_orders(customer_id, 50)
        except BackendError as error:
            return _error(error)

    @tool
    def cancel_order(order_id: str) -> Any:
        """Cancel one of the current customer's orders by order_id. The customer is asked to approve first."""
        decision = interrupt(
            {
                "type": "approval_required",
                "action": "cancel_order",
                "order_id": order_id,
                "message": f"Cancel order {order_id}? Resume with approved true or false.",
            }
        )
        if not (isinstance(decision, dict) and decision.get("approved") is True):
            return {"cancelled": False, "order_id": order_id, "message": "The customer did not approve. Nothing was cancelled."}
        try:
            return {"cancelled": True, "order": backend.cancel_order(customer_id, order_id)}
        except BackendError as error:
            return _error(error)

    @tool
    def create_ticket(subject: str, description: str, order_id: str | None = None) -> Any:
        """Open a support ticket for the current customer. order_id is optional."""
        try:
            return backend.create_ticket(customer_id, subject, description, order_id)
        except BackendError as error:
            return _error(error)

    return [list_orders, cancel_order, create_ticket]
