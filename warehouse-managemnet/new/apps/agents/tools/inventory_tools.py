"""Inventory & storage execution tools (Activities 15-20)."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from apps.agents.models.schemas import (
    CycleCountInput,
    PutawayTaskInput,
    QuarantineDisposalInput,
    ReplenishmentInput,
    StockAdjustmentInput,
    StockTransferInput,
)
from apps.agents.tools.guardrails import execute_guarded_write
from apps.helpers.config import get_settings
from apps.services.mock_systems.wms import (
    assign_cycle_count_task,
    assign_putaway_task,
    create_replenishment_task,
    create_stock_transfer_request,
    raise_stock_adjustment_request,
    request_quarantine_or_disposal,
    validate_cycle_count_task,
    validate_putaway_task,
    validate_quarantine_or_disposal,
    validate_replenishment_request,
    validate_stock_adjustment_request,
    validate_stock_transfer_request,
)
from apps.services.stores.sqlite_db.database import get_db_connection


@tool(args_schema=PutawayTaskInput)
def assign_putaway_task_tool(
    sku_id: str,
    qty: int,
    owner: str,
    dest_bin_id: str | None = None,
    source_bin_id: str = "BIN-RCV-01",
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 15: Assign a putaway task with SKU, quantity, and destination bin in WH-01."""
    return run_putaway_guarded(
        sku_id=sku_id, qty=qty, dest_bin_id=dest_bin_id, owner=owner, source_bin_id=source_bin_id, notes=notes, due_date=due_date
    )


@tool(args_schema=ReplenishmentInput)
def create_replenishment_task_tool(
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 16: Create a replenishment task moving reserve stock to a picking bin in WH-01."""
    return run_replenishment_guarded(
        sku_id=sku_id, qty=qty, source_bin_id=source_bin_id, dest_bin_id=dest_bin_id, owner=owner, notes=notes, due_date=due_date
    )


@tool(args_schema=CycleCountInput)
def assign_cycle_count_task_tool(
    owner: str,
    sku_id: str | None = None,
    bin_id: str | None = None,
    zone: str | None = None,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 17: Assign a cycle-count task for a SKU, bin, or zone in WH-01."""
    return run_cycle_count_guarded(owner=owner, sku_id=sku_id, bin_id=bin_id, zone=zone, notes=notes, due_date=due_date)


@tool(args_schema=StockAdjustmentInput)
def raise_stock_adjustment_tool(count_id: str, reason: str) -> dict[str, Any]:
    """Activity 18: Raise a stock adjustment request for a verified count discrepancy."""
    return run_stock_adjustment_guarded(count_id=count_id, reason=reason)


@tool(args_schema=QuarantineDisposalInput)
def request_quarantine_or_disposal_tool(
    batch_id: str,
    action_type: str,
    qty: int,
    reason: str,
) -> dict[str, Any]:
    """Activity 19: Request quarantine or disposal of damaged or expired stock in WH-01."""
    return run_quarantine_or_disposal_guarded(batch_id=batch_id, action_type=action_type, qty=qty, reason=reason)


@tool(args_schema=StockTransferInput)
def create_stock_transfer_tool(
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_warehouse_id: str,
    dest_bin_id: str,
    source_warehouse_id: str = "WH-01",
    reason: str = "Stock balancing",
) -> dict[str, Any]:
    """Activity 20: Create a stock transfer request (WH-01 bin->bin, WH-01->WH-02, or WH-02->WH-01)."""
    return run_stock_transfer_guarded(
        sku_id=sku_id,
        qty=qty,
        source_bin_id=source_bin_id,
        dest_warehouse_id=dest_warehouse_id,
        dest_bin_id=dest_bin_id,
        source_warehouse_id=source_warehouse_id,
        reason=reason,
    )


def preview_putaway(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = PutawayTaskInput(**arguments)
    with get_db_connection() as conn:
        v = validate_putaway_task(
            conn,
            sku_id=parsed.sku_id,
            qty=parsed.qty,
            dest_bin_id=parsed.dest_bin_id,
            owner=parsed.owner,
            source_bin_id=parsed.source_bin_id,
            notes=parsed.notes,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    summary = (
        f"Assign putaway task: move {v['qty']} {v['unit']} of {v['sku_id']} ({v['sku_name']}) "
        f"from {v['source_bin_id']} to {v['dest_bin_id']}, assigned to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_putaway_guarded(
    sku_id: str,
    qty: int,
    dest_bin_id: str,
    owner: str,
    source_bin_id: str = "BIN-RCV-01",
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"sku_id": sku_id, "qty": qty, "dest_bin_id": dest_bin_id, "owner": owner, "source_bin_id": source_bin_id, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="assign_putaway_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"putaway:{sku_id}:{dest_bin_id}:{qty}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: assign_putaway_task(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


def preview_replenishment_task(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = ReplenishmentInput(**arguments)
    with get_db_connection() as conn:
        v = validate_replenishment_request(
            conn,
            sku_id=parsed.sku_id,
            qty=parsed.qty,
            source_bin_id=parsed.source_bin_id,
            dest_bin_id=parsed.dest_bin_id,
            owner=parsed.owner,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    summary = (
        f"Create replenishment task: move {v['qty']} {v['unit']} of {v['sku_id']} ({v['sku_name']}) "
        f"from {v['source_bin_id']} to {v['dest_bin_id']}, assigned to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_replenishment_guarded(
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"sku_id": sku_id, "qty": qty, "source_bin_id": source_bin_id, "dest_bin_id": dest_bin_id, "owner": owner, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="create_replenishment_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"replenish:{sku_id}:{source_bin_id}:{dest_bin_id}:{qty}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: create_replenishment_task(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


def preview_cycle_count(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = CycleCountInput(**arguments)
    with get_db_connection() as conn:
        v = validate_cycle_count_task(
            conn,
            owner=parsed.owner,
            sku_id=parsed.sku_id,
            bin_id=parsed.bin_id,
            zone=parsed.zone,
            notes=parsed.notes,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    target = ", ".join(p for p in [v["sku_id"], v["bin_id"], v["zone"]] if p)
    summary = f"Assign cycle-count task for [{target}] to {v['owner_name']} ({v['owner_staff_id']})."
    return summary, v


def run_cycle_count_guarded(
    owner: str,
    sku_id: str | None = None,
    bin_id: str | None = None,
    zone: str | None = None,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"owner": owner, "sku_id": sku_id, "bin_id": bin_id, "zone": zone, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="assign_cycle_count_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"cycle:{sku_id}:{bin_id}:{zone}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: assign_cycle_count_task(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


def preview_stock_adjustment(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = StockAdjustmentInput(**arguments)
    with get_db_connection() as conn:
        v = validate_stock_adjustment_request(
            conn, count_id=parsed.count_id, reason=parsed.reason, managed_warehouse_id=settings.managed_warehouse_id
        )
    summary = (
        f"Raise stock adjustment request for {v['count_id']} ({v['sku_id']} - {v['sku_name']} in {v['bin_id']}, "
        f"variance {v['variance']:+d} {v['unit']}): {v['reason']}."
    )
    return summary, v


def run_stock_adjustment_guarded(
    count_id: str,
    reason: str,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"count_id": count_id, "reason": reason}
    return execute_guarded_write(
        tool_name="raise_stock_adjustment_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"adj:{count_id}:{reason}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: raise_stock_adjustment_request(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


def preview_quarantine_or_disposal(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = QuarantineDisposalInput(**arguments)
    with get_db_connection() as conn:
        v = validate_quarantine_or_disposal(
            conn,
            batch_id=parsed.batch_id,
            action_type=parsed.action_type,
            qty=parsed.qty,
            reason=parsed.reason,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    summary = (
        f"Submit {v['action_type']} request for {v['qty']} {v['unit']} of batch {v['batch_id']} "
        f"({v['sku_id']} - {v['sku_name']}): {v['reason']}."
    )
    return summary, v


def run_quarantine_or_disposal_guarded(
    batch_id: str,
    action_type: str,
    qty: int,
    reason: str,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"batch_id": batch_id, "action_type": action_type, "qty": qty, "reason": reason}
    return execute_guarded_write(
        tool_name="request_quarantine_or_disposal_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"qd:{batch_id}:{action_type}:{qty}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: request_quarantine_or_disposal(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


def preview_stock_transfer(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = StockTransferInput(**arguments)
    with get_db_connection() as conn:
        v = validate_stock_transfer_request(
            conn,
            sku_id=parsed.sku_id,
            qty=parsed.qty,
            source_bin_id=parsed.source_bin_id,
            dest_warehouse_id=parsed.dest_warehouse_id,
            dest_bin_id=parsed.dest_bin_id,
            source_warehouse_id=parsed.source_warehouse_id,
            reason=parsed.reason,
            managed_warehouse_id=settings.managed_warehouse_id,
            transfer_warehouse_id=settings.transfer_warehouse_id,
        )
    summary = (
        f"Create stock transfer request: {v['qty']} {v['unit']} of {v['sku_id']} ({v['sku_name']}) "
        f"from {v['source_warehouse_id']}/{v['source_bin_id']} to {v['dest_warehouse_id']}/{v['dest_bin_id']}."
    )
    return summary, v


def run_stock_transfer_guarded(
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_warehouse_id: str,
    dest_bin_id: str,
    source_warehouse_id: str = "WH-01",
    reason: str = "Stock balancing",
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {
        "sku_id": sku_id,
        "qty": qty,
        "source_bin_id": source_bin_id,
        "source_warehouse_id": source_warehouse_id,
        "dest_warehouse_id": dest_warehouse_id,
        "dest_bin_id": dest_bin_id,
        "reason": reason,
    }
    return execute_guarded_write(
        tool_name="create_stock_transfer_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"xfer:{sku_id}:{source_warehouse_id}:{source_bin_id}:{dest_bin_id}:{qty}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: create_stock_transfer_request(
            conn,
            **payload,
            managed_warehouse_id=settings.managed_warehouse_id,
            transfer_warehouse_id=settings.transfer_warehouse_id,
        ),
    )


INVENTORY_TOOLS = [
    assign_putaway_task_tool,
    create_replenishment_task_tool,
    assign_cycle_count_task_tool,
    raise_stock_adjustment_tool,
    request_quarantine_or_disposal_tool,
    create_stock_transfer_tool,
]
INVENTORY_PREVIEWS = {
    "assign_putaway_task_tool": preview_putaway,
    "create_replenishment_task_tool": preview_replenishment_task,
    "assign_cycle_count_task_tool": preview_cycle_count,
    "raise_stock_adjustment_tool": preview_stock_adjustment,
    "request_quarantine_or_disposal_tool": preview_quarantine_or_disposal,
    "create_stock_transfer_tool": preview_stock_transfer,
}
INVENTORY_RUNNERS = {
    "assign_putaway_task_tool": run_putaway_guarded,
    "create_replenishment_task_tool": run_replenishment_guarded,
    "assign_cycle_count_task_tool": run_cycle_count_guarded,
    "raise_stock_adjustment_tool": run_stock_adjustment_guarded,
    "request_quarantine_or_disposal_tool": run_quarantine_or_disposal_guarded,
    "create_stock_transfer_tool": run_stock_transfer_guarded,
}

# Backwards-compatible aliases used in earlier imports/tests
EXECUTION_TOOLS = INVENTORY_TOOLS
PREVIEW_VALIDATORS = INVENTORY_PREVIEWS
GUARDED_RUNNERS = INVENTORY_RUNNERS
