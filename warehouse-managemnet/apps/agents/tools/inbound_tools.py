"""Inbound execution tools (Activities 11-14)."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from apps.agents.models.schemas import (
    GrDiscrepancyInput,
    InboundDockInput,
    QcTaskInput,
    UnloadingTaskInput,
)
from apps.agents.tools.guardrails import execute_guarded_write
from apps.helpers.config import get_settings
from apps.services.mock_systems.tms_hr import (
    schedule_inbound_dock_appointment,
    validate_inbound_dock_appointment,
)
from apps.services.mock_systems.wms import (
    assign_unloading_task,
    create_qc_task,
    record_gr_discrepancy,
    validate_gr_discrepancy,
    validate_qc_task,
    validate_unloading_task,
)
from apps.services.stores.sqlite_db.database import get_db_connection


@tool(args_schema=InboundDockInput)
def schedule_inbound_dock_tool(
    delivery_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
) -> dict[str, Any]:
    """Activity 11: Schedule an inbound dock appointment for a delivery and time slot in WH-01."""
    return run_inbound_dock_guarded(delivery_id=delivery_id, dock_id=dock_id, slot_start=slot_start, slot_end=slot_end)


@tool(args_schema=UnloadingTaskInput)
def assign_unloading_task_tool(
    delivery_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 12: Assign an unloading and goods-receipt task to a warehouse operator."""
    return run_unloading_task_guarded(delivery_id=delivery_id, owner=owner, notes=notes, due_date=due_date)


@tool(args_schema=GrDiscrepancyInput)
def record_gr_discrepancy_tool(
    delivery_id: str,
    sku_id: str,
    discrepancy_type: str,
    qty: int,
    notes: str = "",
) -> dict[str, Any]:
    """Activity 13: Record a goods-receipt discrepancy (MISSING, EXCESS, or DAMAGED)."""
    return run_gr_discrepancy_guarded(
        delivery_id=delivery_id, sku_id=sku_id, discrepancy_type=discrepancy_type, qty=qty, notes=notes
    )


@tool(args_schema=QcTaskInput)
def create_qc_task_tool(
    batch_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 14: Create a quality inspection task for a received batch in WH-01."""
    return run_qc_task_guarded(batch_id=batch_id, owner=owner, notes=notes, due_date=due_date)


def preview_inbound_dock(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = InboundDockInput(**arguments)
    with get_db_connection() as conn:
        v = validate_inbound_dock_appointment(
            conn,
            delivery_id=parsed.delivery_id,
            dock_id=parsed.dock_id,
            slot_start=parsed.slot_start,
            slot_end=parsed.slot_end,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    summary = (
        f"Schedule inbound dock {v['dock_id']} for delivery {v['delivery_id']} "
        f"({v['sku_id']} - {v['sku_name']}) from {v['slot_start']} to {v['slot_end']}."
    )
    return summary, v


def run_inbound_dock_guarded(
    delivery_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"delivery_id": delivery_id, "dock_id": dock_id, "slot_start": slot_start, "slot_end": slot_end}
    return execute_guarded_write(
        tool_name="schedule_inbound_dock_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"inb-dock:{delivery_id}:{dock_id}:{slot_start}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: schedule_inbound_dock_appointment(
            conn, **payload, managed_warehouse_id=settings.managed_warehouse_id
        ),
    )


def preview_unloading_task(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = UnloadingTaskInput(**arguments)
    with get_db_connection() as conn:
        v = validate_unloading_task(conn, delivery_id=parsed.delivery_id, owner=parsed.owner, notes=parsed.notes)
    summary = (
        f"Assign unloading & GR task for {v['delivery_id']} ({v['sku_id']} - {v['sku_name']}, "
        f"{v['qty']} {v['unit']}) to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_unloading_task_guarded(
    delivery_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    payload = {"delivery_id": delivery_id, "owner": owner, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="assign_unloading_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"unload:{delivery_id}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: assign_unloading_task(conn, **payload),
    )


def preview_gr_discrepancy(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = GrDiscrepancyInput(**arguments)
    with get_db_connection() as conn:
        v = validate_gr_discrepancy(
            conn,
            delivery_id=parsed.delivery_id,
            sku_id=parsed.sku_id,
            discrepancy_type=parsed.discrepancy_type,
            qty=parsed.qty,
            notes=parsed.notes,
        )
    summary = (
        f"Record {v['discrepancy_type']} GR discrepancy of {v['qty']} {v['unit']} for "
        f"{v['sku_id']} ({v['sku_name']}) on delivery {v['delivery_id']}."
    )
    return summary, v


def run_gr_discrepancy_guarded(
    delivery_id: str,
    sku_id: str,
    discrepancy_type: str,
    qty: int,
    notes: str = "",
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    payload = {"delivery_id": delivery_id, "sku_id": sku_id, "discrepancy_type": discrepancy_type, "qty": qty, "notes": notes}
    return execute_guarded_write(
        tool_name="record_gr_discrepancy_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"gr-disc:{delivery_id}:{sku_id}:{discrepancy_type}:{qty}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: record_gr_discrepancy(conn, **payload),
    )


def preview_qc_task(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = QcTaskInput(**arguments)
    with get_db_connection() as conn:
        v = validate_qc_task(
            conn, batch_id=parsed.batch_id, owner=parsed.owner, notes=parsed.notes, managed_warehouse_id=settings.managed_warehouse_id
        )
    summary = (
        f"Create QC inspection task for batch {v['batch_id']} ({v['sku_id']} - {v['sku_name']}) "
        f"assigned to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_qc_task_guarded(
    batch_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"batch_id": batch_id, "owner": owner, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="create_qc_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"qc:{batch_id}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: create_qc_task(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


INBOUND_TOOLS = [
    schedule_inbound_dock_tool,
    assign_unloading_task_tool,
    record_gr_discrepancy_tool,
    create_qc_task_tool,
]
INBOUND_PREVIEWS = {
    "schedule_inbound_dock_tool": preview_inbound_dock,
    "assign_unloading_task_tool": preview_unloading_task,
    "record_gr_discrepancy_tool": preview_gr_discrepancy,
    "create_qc_task_tool": preview_qc_task,
}
INBOUND_RUNNERS = {
    "schedule_inbound_dock_tool": run_inbound_dock_guarded,
    "assign_unloading_task_tool": run_unloading_task_guarded,
    "record_gr_discrepancy_tool": run_gr_discrepancy_guarded,
    "create_qc_task_tool": run_qc_task_guarded,
}
