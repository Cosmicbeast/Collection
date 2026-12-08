"""Outbound & returns execution tools (Activities 21-26)."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from apps.agents.models.schemas import (
    DispatchDockInput,
    PackingTaskInput,
    PickingTaskInput,
    ReprioritizeOrderInput,
    ReturnInspectionInput,
    ShipmentHandoverInput,
)
from apps.agents.tools.guardrails import execute_guarded_write
from apps.helpers.config import get_settings
from apps.services.mock_systems.erp_oms import (
    assign_packing_task,
    create_picking_task,
    create_return_inspection_task,
    record_shipment_handover,
    reprioritize_outbound_order,
    validate_packing_task,
    validate_picking_task,
    validate_reprioritize_order,
    validate_return_inspection_task,
    validate_shipment_handover,
)
from apps.services.mock_systems.tms_hr import (
    schedule_dispatch_dock_and_loading,
    validate_dispatch_dock_and_loading,
)
from apps.services.stores.sqlite_db.database import get_db_connection


@tool(args_schema=PickingTaskInput)
def create_picking_task_tool(order_id: str, owner: str, notes: str = "", due_date: str | None = None) -> dict[str, Any]:
    """Activity 21: Create a picking task for an outbound order and assign an operator."""
    return run_picking_task_guarded(order_id=order_id, owner=owner, notes=notes, due_date=due_date)


@tool(args_schema=ReprioritizeOrderInput)
def reprioritize_order_tool(order_id: str, priority: str, reason: str = "") -> dict[str, Any]:
    """Activity 22: Reprioritize an urgent outbound order in the picking queue."""
    return run_reprioritize_guarded(order_id=order_id, priority=priority, reason=reason)


@tool(args_schema=PackingTaskInput)
def assign_packing_task_tool(order_id: str, owner: str, notes: str = "", due_date: str | None = None) -> dict[str, Any]:
    """Activity 23: Assign a packing and shipment verification task for a picked order."""
    return run_packing_task_guarded(order_id=order_id, owner=owner, notes=notes, due_date=due_date)


@tool(args_schema=DispatchDockInput)
def schedule_dispatch_loading_tool(
    order_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 24: Schedule a dispatch dock slot and vehicle loading task in WH-01."""
    return run_dispatch_loading_guarded(
        order_id=order_id, dock_id=dock_id, slot_start=slot_start, slot_end=slot_end, owner=owner, notes=notes, due_date=due_date
    )


@tool(args_schema=ShipmentHandoverInput)
def record_shipment_handover_tool(order_id: str, carrier: str, handover_ref: str) -> dict[str, Any]:
    """Activity 25: Record shipment handover with order, carrier, and handover reference number."""
    return run_shipment_handover_guarded(order_id=order_id, carrier=carrier, handover_ref=handover_ref)


@tool(args_schema=ReturnInspectionInput)
def create_return_inspection_tool(
    sku_id: str,
    qty: int,
    return_ref: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 26: Create a return inspection and restocking task for returned goods."""
    return run_return_inspection_guarded(sku_id=sku_id, qty=qty, return_ref=return_ref, owner=owner, notes=notes, due_date=due_date)


def preview_picking_task(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = PickingTaskInput(**arguments)
    with get_db_connection() as conn:
        v = validate_picking_task(
            conn, order_id=parsed.order_id, owner=parsed.owner, notes=parsed.notes, managed_warehouse_id=settings.managed_warehouse_id
        )
    summary = (
        f"Create picking task for order {v['order_id']} ({v['sku_id']} - {v['sku_name']}, "
        f"{v['qty']} {v['unit']}) assigned to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_picking_task_guarded(
    order_id: str, owner: str, notes: str = "", due_date: str | None = None, idempotency_key: str | None = None, trace_id: str = ""
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"order_id": order_id, "owner": owner, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="create_picking_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"pick:{order_id}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: create_picking_task(conn, **payload, managed_warehouse_id=settings.managed_warehouse_id),
    )


def preview_reprioritize(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = ReprioritizeOrderInput(**arguments)
    with get_db_connection() as conn:
        v = validate_reprioritize_order(conn, order_id=parsed.order_id, priority=parsed.priority, reason=parsed.reason)
    summary = f"Reprioritize order {v['order_id']} ({v['sku_id']} - {v['sku_name']}) from {v['old_priority']} to {v['new_priority']}."
    return summary, v


def run_reprioritize_guarded(
    order_id: str, priority: str, reason: str = "", idempotency_key: str | None = None, trace_id: str = ""
) -> dict[str, Any]:
    payload = {"order_id": order_id, "priority": priority, "reason": reason}
    return execute_guarded_write(
        tool_name="reprioritize_order_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"prio:{order_id}:{priority}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: reprioritize_outbound_order(conn, **payload),
    )


def preview_packing_task(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = PackingTaskInput(**arguments)
    with get_db_connection() as conn:
        v = validate_packing_task(conn, order_id=parsed.order_id, owner=parsed.owner, notes=parsed.notes)
    summary = (
        f"Assign packing & shipment verification for {v['order_id']} ({v['sku_id']} - {v['sku_name']}) "
        f"to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_packing_task_guarded(
    order_id: str, owner: str, notes: str = "", due_date: str | None = None, idempotency_key: str | None = None, trace_id: str = ""
) -> dict[str, Any]:
    payload = {"order_id": order_id, "owner": owner, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="assign_packing_task_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"pack:{order_id}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: assign_packing_task(conn, **payload),
    )


def preview_dispatch_loading(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = DispatchDockInput(**arguments)
    with get_db_connection() as conn:
        v = validate_dispatch_dock_and_loading(
            conn,
            order_id=parsed.order_id,
            dock_id=parsed.dock_id,
            slot_start=parsed.slot_start,
            slot_end=parsed.slot_end,
            owner=parsed.owner,
            notes=parsed.notes,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    summary = (
        f"Book dispatch dock {v['dock_id']} ({v['slot_start']} to {v['slot_end']}) and assign loading "
        f"for {v['order_id']} to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_dispatch_loading_guarded(
    order_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {
        "order_id": order_id,
        "dock_id": dock_id,
        "slot_start": slot_start,
        "slot_end": slot_end,
        "owner": owner,
        "notes": notes,
        "due_date": due_date,
    }
    return execute_guarded_write(
        tool_name="schedule_dispatch_loading_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"dsp-dock:{order_id}:{dock_id}:{slot_start}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: schedule_dispatch_dock_and_loading(
            conn, **payload, managed_warehouse_id=settings.managed_warehouse_id
        ),
    )


def preview_shipment_handover(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = ShipmentHandoverInput(**arguments)
    with get_db_connection() as conn:
        v = validate_shipment_handover(
            conn, order_id=parsed.order_id, carrier=parsed.carrier, handover_ref=parsed.handover_ref
        )
    summary = f"Record shipment handover for {v['order_id']} via {v['carrier']} (Ref: {v['handover_ref']})."
    return summary, v


def run_shipment_handover_guarded(
    order_id: str, carrier: str, handover_ref: str, idempotency_key: str | None = None, trace_id: str = ""
) -> dict[str, Any]:
    payload = {"order_id": order_id, "carrier": carrier, "handover_ref": handover_ref}
    return execute_guarded_write(
        tool_name="record_shipment_handover_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"handover:{order_id}:{handover_ref}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: record_shipment_handover(conn, **payload),
    )


def preview_return_inspection(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = ReturnInspectionInput(**arguments)
    with get_db_connection() as conn:
        v = validate_return_inspection_task(
            conn,
            sku_id=parsed.sku_id,
            qty=parsed.qty,
            return_ref=parsed.return_ref,
            owner=parsed.owner,
            notes=parsed.notes,
        )
    summary = (
        f"Create return inspection & restocking task for {v['qty']} {v['unit']} of "
        f"{v['sku_id']} ({v['sku_name']}, Ref: {v['return_ref']}) assigned to {v['owner_name']} ({v['owner_staff_id']})."
    )
    return summary, v


def run_return_inspection_guarded(
    sku_id: str,
    qty: int,
    return_ref: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    payload = {"sku_id": sku_id, "qty": qty, "return_ref": return_ref, "owner": owner, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="create_return_inspection_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"ret:{return_ref}:{sku_id}:{qty}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: create_return_inspection_task(conn, **payload),
    )


OUTBOUND_TOOLS = [
    create_picking_task_tool,
    reprioritize_order_tool,
    assign_packing_task_tool,
    schedule_dispatch_loading_tool,
    record_shipment_handover_tool,
    create_return_inspection_tool,
]
OUTBOUND_PREVIEWS = {
    "create_picking_task_tool": preview_picking_task,
    "reprioritize_order_tool": preview_reprioritize,
    "assign_packing_task_tool": preview_packing_task,
    "schedule_dispatch_loading_tool": preview_dispatch_loading,
    "record_shipment_handover_tool": preview_shipment_handover,
    "create_return_inspection_tool": preview_return_inspection,
}
OUTBOUND_RUNNERS = {
    "create_picking_task_tool": run_picking_task_guarded,
    "reprioritize_order_tool": run_reprioritize_guarded,
    "assign_packing_task_tool": run_packing_task_guarded,
    "schedule_dispatch_loading_tool": run_dispatch_loading_guarded,
    "record_shipment_handover_tool": run_shipment_handover_guarded,
    "create_return_inspection_tool": run_return_inspection_guarded,
}
