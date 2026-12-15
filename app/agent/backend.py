"""Local/test backend: a DynamoDB table accessed through lambdas/orders/orders_core.py.

orders_core lives in lambdas/orders and is NOT packaged with the agent runtime, so it is imported
lazily. On AgentCore the agent will call the Gateway instead (step 4); it must raise BackendError too.
"""

from __future__ import annotations

from typing import Any


class BackendError(Exception):
    """A business error that is safe to show to the model (no internals)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class TableBackend:
    def __init__(self, table: Any) -> None:
        self._table = table

    def _call(self, name: str, *args: Any) -> Any:
        import orders_core

        try:
            return getattr(orders_core, name)(self._table, *args)
        except orders_core.OrderError as error:
            raise BackendError(error.code, error.message) from error

    def list_orders(self, customer_id: str, limit: int) -> list[dict[str, Any]]:
        return self._call("list_orders", customer_id, limit)

    def cancel_order(self, customer_id: str, order_id: str) -> dict[str, Any]:
        return self._call("cancel_order", customer_id, order_id)

    def create_ticket(self, customer_id: str, subject: str, description: str, order_id: str | None) -> dict[str, Any]:
        return self._call("create_ticket", customer_id, subject, description, order_id)
