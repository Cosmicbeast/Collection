"""Execution tools for inventory operations (Slice 1: Activity 16)."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from apps.agents.models.schemas import ReplenishmentInput
from apps.agents.tools.guardrails import execute_guarded_write
from apps.helpers.config import get_settings
from apps.services.mock_systems.wms import create_replenishment_task, validate_replenishment_request
from apps.services.stores.sqlite_db.database import get_db_connection


@tool(args_schema=ReplenishmentInput)
def create_replenishment_task_tool(
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    owner: str,
    notes: str = "",
) -> dict[str, Any]:
    """Create a warehouse replenishment task moving reserve stock to a picking bin in WH-01 (requires manager approval)."""
    return run_replenishment_guarded(
        sku_id=sku_id,
        qty=qty,
        source_bin_id=source_bin_id,
        dest_bin_id=dest_bin_id,
        owner=owner,
        notes=notes,
    )


def preview_replenishment_task(arguments: dict[str, Any]) -> dict[str, Any]:
    """Validate replenishment inputs before asking the manager for approval."""
    settings = get_settings()
    parsed = ReplenishmentInput(**arguments)
    with get_db_connection() as conn:
        return validate_replenishment_request(
            conn,
            sku_id=parsed.sku_id,
            qty=parsed.qty,
            source_bin_id=parsed.source_bin_id,
            dest_bin_id=parsed.dest_bin_id,
            owner=parsed.owner,
            managed_warehouse_id=settings.managed_warehouse_id,
        )


def run_replenishment_guarded(
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    owner: str,
    notes: str = "",
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    """Execute Activity 16 inside the guarded write wrapper."""
    settings = get_settings()
    payload = {
        "sku_id": sku_id,
        "qty": qty,
        "source_bin_id": source_bin_id,
        "dest_bin_id": dest_bin_id,
        "owner": owner,
        "notes": notes,
    }
    key = idempotency_key or f"replenish:{sku_id}:{source_bin_id}:{dest_bin_id}:{qty}:{owner}"
    return execute_guarded_write(
        tool_name="create_replenishment_task_tool",
        agent_name="execution_agent",
        idempotency_key=key,
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: create_replenishment_task(
            conn=conn,
            sku_id=sku_id,
            qty=qty,
            source_bin_id=source_bin_id,
            dest_bin_id=dest_bin_id,
            owner=owner,
            notes=notes,
            managed_warehouse_id=settings.managed_warehouse_id,
        ),
    )


EXECUTION_TOOLS = [create_replenishment_task_tool]
PREVIEW_VALIDATORS = {
    "create_replenishment_task_tool": preview_replenishment_task,
}
GUARDED_RUNNERS = {
    "create_replenishment_task_tool": run_replenishment_guarded,
}
