"""HITL approval/rejection resume endpoint + deterministic direct UI task-update proposal."""

from __future__ import annotations

import json
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from apps.agents.hitl.hitl_gate import (
    build_action_preview,
    compute_payload_hash,
    save_pending_approval,
    update_pending_approval_status,
)
from apps.agents.tools.execution_registry import ALL_GUARDED_RUNNERS, ALL_PREVIEW_VALIDATORS
from apps.agents.tools.guardrails import ToolExecutionError, record_rejected_action
from apps.api.dependencies.dependencies import AppDependencies, get_app_dependencies
from apps.api.models.schema import AgentApiResponse, HitlRequest, TaskUpdateProposeRequest
from apps.services.stores.sqlite_db.database import get_db_connection

hitl_router = APIRouter(prefix="/hitl", tags=["hitl"])


@hitl_router.post("/propose-task-update", response_model=AgentApiResponse)
def propose_task_update(payload: TaskUpdateProposeRequest) -> AgentApiResponse:
    """Create a hash-bound HITL Approval preview directly from Task Board buttons (zero LLM calls)."""
    tool_name = "update_task_or_ticket_tool"
    validator = ALL_PREVIEW_VALIDATORS[tool_name]
    args = {"ref_id": payload.ref_id, "status": payload.status, "notes": payload.notes}
    try:
        summary, validated = validator(args)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    preview = build_action_preview(
        thread_id=payload.thread_id,
        tool_name=tool_name,
        summary=summary,
        validated=validated,
    )
    save_pending_approval(payload.thread_id, preview, args)
    return AgentApiResponse(
        thread_id=payload.thread_id,
        status="awaiting_approval",
        pending_approval=preview.model_dump(),
        answer="",
    )


@hitl_router.post("", response_model=AgentApiResponse)
def hitl_endpoint(
    payload: HitlRequest,
    deps: AppDependencies = Depends(get_app_dependencies),
) -> AgentApiResponse:
    """Resume a paused LangGraph execution OR a persisted direct UI proposal with D4 re-validation."""
    # Check if there is a direct UI pending_approval row for this thread not driven by LangGraph interrupt
    with get_db_connection() as conn:
        pending_row = conn.execute(
            """
            SELECT * FROM pending_approvals
            WHERE thread_id = ? AND status = 'PENDING'
            ORDER BY created_at DESC LIMIT 1;
            """,
            (payload.thread_id,),
        ).fetchone()

    snapshot = deps.graph.graph.get_state({"configurable": {"thread_id": payload.thread_id}})
    has_graph_interrupt = any(getattr(t, "interrupts", None) for t in snapshot.tasks)

    if not has_graph_interrupt and pending_row:
        tool_name = pending_row["tool_name"]
        args = json.loads(pending_row["arguments_json"])
        stored_preview = json.loads(pending_row["preview_json"])
        trace_id = f"TRC-{uuid4().hex[:8].upper()}"

        if not payload.approved:
            update_pending_approval_status(pending_row["approval_id"], "REJECTED")
            record_rejected_action(tool_name=tool_name, agent_name="ui_task_board", payload=args, trace_id=trace_id)
            return AgentApiResponse(
                thread_id=payload.thread_id,
                status="completed",
                answer="Action cancelled. Warehouse data remains unchanged.",
                pending_approval=None,
            )

        if payload.payload_hash and payload.payload_hash != pending_row["payload_hash"]:
            update_pending_approval_status(pending_row["approval_id"], "STALE")
            return AgentApiResponse(
                thread_id=payload.thread_id,
                status="completed",
                answer="Approval refused: preview hash mismatch. Please re-open the action.",
                pending_approval=None,
            )

        validator = ALL_PREVIEW_VALIDATORS[tool_name]
        try:
            fresh_summary, fresh_validated = validator(args)
        except Exception as exc:
            update_pending_approval_status(pending_row["approval_id"], "STALE")
            return AgentApiResponse(
                thread_id=payload.thread_id,
                status="completed",
                answer=f"Approval refused: warehouse state changed ({exc}).",
                pending_approval=None,
            )

        fresh_hash = compute_payload_hash(tool_name, fresh_validated)
        if fresh_hash != pending_row["payload_hash"]:
            update_pending_approval_status(pending_row["approval_id"], "STALE")
            refreshed = build_action_preview(
                thread_id=payload.thread_id,
                tool_name=tool_name,
                summary=fresh_summary,
                validated=fresh_validated,
            )
            save_pending_approval(payload.thread_id, refreshed, args)
            return AgentApiResponse(
                thread_id=payload.thread_id,
                status="awaiting_approval",
                pending_approval=refreshed.model_dump(),
                answer="",
            )

        runner = ALL_GUARDED_RUNNERS[tool_name]
        try:
            res = runner(**args, idempotency_key=stored_preview["idempotency_key"], trace_id=trace_id)
            update_pending_approval_status(pending_row["approval_id"], "APPROVED")
            return AgentApiResponse(
                thread_id=payload.thread_id,
                status="completed",
                answer=f"Updated **{res.get('reference_id')}** to **{res.get('status')}**.",
                pending_approval=None,
            )
        except ToolExecutionError as exc:
            update_pending_approval_status(pending_row["approval_id"], "STALE")
            return AgentApiResponse(
                thread_id=payload.thread_id,
                status="completed",
                answer=f"Update failed: {exc}",
                pending_approval=None,
            )

    try:
        result = deps.graph.resume_hitl(
            thread_id=payload.thread_id,
            approved=payload.approved,
        )
        return AgentApiResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
