"""Workforce, service desk, task lifecycle & summary tools (Activities 27-30)."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from apps.agents.models.schemas import (
    DailySummaryInput,
    MaintenanceSafetyTicketInput,
    ShiftCoverageInput,
    UpdateTaskTicketInput,
)
from apps.agents.tools.guardrails import execute_guarded_write
from apps.helpers.config import get_settings
from apps.services.mock_systems.service_desk import (
    raise_maintenance_safety_ticket,
    send_daily_summary,
    update_task_or_ticket,
    validate_daily_summary,
    validate_maintenance_safety_ticket,
    validate_task_or_ticket_update,
)
from apps.services.mock_systems.tms_hr import (
    reassign_or_cover_shift,
    validate_shift_coverage_or_reassign,
)
from apps.services.stores.sqlite_db.database import get_db_connection


@tool(args_schema=ShiftCoverageInput)
def reassign_or_cover_shift_tool(
    owner: str,
    task_id: str | None = None,
    shift_id: str | None = None,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 27: Request shift coverage or reassign an existing task to an available operator."""
    return run_shift_coverage_guarded(owner=owner, task_id=task_id, shift_id=shift_id, notes=notes, due_date=due_date)


@tool(args_schema=MaintenanceSafetyTicketInput)
def raise_maintenance_safety_ticket_tool(
    category: str,
    zone_or_equipment: str,
    description: str,
    priority: str = "HIGH",
    owner: str | None = None,
    due_date: str | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Activity 28: Raise a maintenance or safety ticket for equipment or a WH-01 zone."""
    return run_ticket_guarded(
        category=category, zone_or_equipment=zone_or_equipment, description=description, priority=priority, owner=owner, due_date=due_date, notes=notes
    )


@tool(args_schema=UpdateTaskTicketInput)
def update_task_or_ticket_tool(
    ref_id: str,
    status: str,
    notes: str,
    owner: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Activity 29: Update, close, or escalate an existing task (TASK-...) or ticket (TKT-...) with notes, due date, and owner."""
    return run_update_task_ticket_guarded(ref_id=ref_id, status=status, notes=notes, owner=owner, due_date=due_date)


@tool(args_schema=DailySummaryInput)
def send_daily_summary_tool(recipient: str = "Operations Manager") -> dict[str, Any]:
    """Activity 30: Send a mock daily warehouse performance summary to the operations manager."""
    return run_daily_summary_guarded(recipient=recipient)


def preview_shift_coverage(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = ShiftCoverageInput(**arguments)
    with get_db_connection() as conn:
        v = validate_shift_coverage_or_reassign(
            conn, owner=parsed.owner, task_id=parsed.task_id, shift_id=parsed.shift_id, notes=parsed.notes
        )
    target = v["task_id"] or f"{v['shift_id']} ({v['shift_name']})"
    summary = f"Assign coverage / reassign [{target}] to {v['owner_name']} ({v['owner_staff_id']})."
    return summary, v


def run_shift_coverage_guarded(
    owner: str,
    task_id: str | None = None,
    shift_id: str | None = None,
    notes: str = "",
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    payload = {"owner": owner, "task_id": task_id, "shift_id": shift_id, "notes": notes, "due_date": due_date}
    return execute_guarded_write(
        tool_name="reassign_or_cover_shift_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"shift:{task_id}:{shift_id}:{owner}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: reassign_or_cover_shift(conn, **payload),
    )


def preview_ticket(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = MaintenanceSafetyTicketInput(**arguments)
    with get_db_connection() as conn:
        v = validate_maintenance_safety_ticket(
            conn,
            category=parsed.category,
            zone_or_equipment=parsed.zone_or_equipment,
            description=parsed.description,
            priority=parsed.priority,
            owner=parsed.owner,
            due_date=parsed.due_date,
            notes=parsed.notes,
            managed_warehouse_id=settings.managed_warehouse_id,
        )
    summary = (
        f"Raise {v['category']} ticket ({v['priority']}) for {v['zone_or_equipment']} "
        f"[Owner: {v['owner_name']}, Due: {v['due_date']}]: {v['description']}"
    )
    return summary, v


def run_ticket_guarded(
    category: str,
    zone_or_equipment: str,
    description: str,
    priority: str = "HIGH",
    owner: str | None = None,
    due_date: str | None = None,
    notes: str = "",
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {
        "category": category,
        "zone_or_equipment": zone_or_equipment,
        "description": description,
        "priority": priority,
        "owner": owner,
        "due_date": due_date,
        "notes": notes,
    }
    return execute_guarded_write(
        tool_name="raise_maintenance_safety_ticket_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"tkt:{category}:{zone_or_equipment}:{description[:30]}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: raise_maintenance_safety_ticket(
            conn, **payload, managed_warehouse_id=settings.managed_warehouse_id
        ),
    )


def preview_update_task_ticket(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parsed = UpdateTaskTicketInput(**arguments)
    with get_db_connection() as conn:
        v = validate_task_or_ticket_update(
            conn, ref_id=parsed.ref_id, status=parsed.status, notes=parsed.notes, owner=parsed.owner, due_date=parsed.due_date
        )
    summary = f"Update {v['record_type']} {v['ref_id']} status ({v['old_status']} -> {v['new_status']}) with notes."
    return summary, v


def run_update_task_ticket_guarded(
    ref_id: str,
    status: str,
    notes: str,
    owner: str | None = None,
    due_date: str | None = None,
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    payload = {"ref_id": ref_id, "status": status, "notes": notes, "owner": owner, "due_date": due_date}
    return execute_guarded_write(
        tool_name="update_task_or_ticket_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"upd:{ref_id}:{status}:{notes[:25]}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: update_task_or_ticket(conn, **payload),
    )


def preview_daily_summary(arguments: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    settings = get_settings()
    parsed = DailySummaryInput(**arguments)
    with get_db_connection() as conn:
        v = validate_daily_summary(
            conn,
            target_date=settings.effective_today,
            recipient=parsed.recipient,
            warehouse_id=settings.managed_warehouse_id,
        )
    summary = f"Send mock daily performance summary '{v['subject']}' to {v['recipient']}."
    return summary, v


def run_daily_summary_guarded(
    recipient: str = "Operations Manager",
    idempotency_key: str | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    settings = get_settings()
    payload = {"recipient": recipient}
    return execute_guarded_write(
        tool_name="send_daily_summary_tool",
        agent_name="execution_agent",
        idempotency_key=idempotency_key or f"summary:{settings.effective_today.isoformat()}:{recipient}",
        payload=payload,
        trace_id=trace_id,
        fn=lambda conn: send_daily_summary(
            conn,
            target_date=settings.effective_today,
            recipient=recipient,
            warehouse_id=settings.managed_warehouse_id,
        ),
    )


OPS_DESK_TOOLS = [
    reassign_or_cover_shift_tool,
    raise_maintenance_safety_ticket_tool,
    update_task_or_ticket_tool,
    send_daily_summary_tool,
]
OPS_DESK_PREVIEWS = {
    "reassign_or_cover_shift_tool": preview_shift_coverage,
    "raise_maintenance_safety_ticket_tool": preview_ticket,
    "update_task_or_ticket_tool": preview_update_task_ticket,
    "send_daily_summary_tool": preview_daily_summary,
}
OPS_DESK_RUNNERS = {
    "reassign_or_cover_shift_tool": run_shift_coverage_guarded,
    "raise_maintenance_safety_ticket_tool": run_ticket_guarded,
    "update_task_or_ticket_tool": run_update_task_ticket_guarded,
    "send_daily_summary_tool": run_daily_summary_guarded,
}
