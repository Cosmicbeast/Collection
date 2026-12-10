"""Universal Human-In-The-Loop (HITL) approval gate with D4 hash binding, re-validation, and persistence."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Literal
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.graph import END
from langgraph.types import Command, interrupt

from apps.agents.models.agents_state import AgentState
from apps.agents.models.schemas import ActionPreview
from apps.agents.tools.execution_registry import (
    ALL_GUARDED_RUNNERS,
    ALL_PREVIEW_VALIDATORS,
    build_preview_presentation,
)
from apps.agents.tools.guardrails import ToolExecutionError, record_rejected_action
from apps.services.stores.sqlite_db.database import get_db_connection


def compute_payload_hash(tool_name: str, validated: dict[str, Any]) -> str:
    """D4: Deterministic SHA-256 hash binding approval to exact validated preview content."""
    canonical = json.dumps({"tool_name": tool_name, "details": validated}, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_action_preview(
    *,
    thread_id: str,
    tool_name: str,
    summary: str,
    validated: dict[str, Any],
) -> ActionPreview:
    """Construct an ActionPreview with activity metadata, impact summary, and D4 payload_hash."""
    approval_id = f"APR-{uuid4().hex[:8].upper()}"
    idempotency_key = f"{thread_id}:{approval_id}"
    activity_id, activity_label, impact_summary, highlighted_bins = build_preview_presentation(tool_name, validated)
    payload_hash = compute_payload_hash(tool_name, validated)
    return ActionPreview(
        approval_id=approval_id,
        tool_name=tool_name,
        activity_id=activity_id,
        activity_label=activity_label,
        summary=summary,
        impact_summary=impact_summary,
        highlighted_bins=highlighted_bins,
        warning_note="Awaiting approval. System state remains unchanged.",
        payload_hash=payload_hash,
        details=validated,
        idempotency_key=idempotency_key,
    )


def save_pending_approval(thread_id: str, preview: ActionPreview, arguments: dict[str, Any]) -> None:
    """D4: Persist pending preview in SQLite so it survives server restarts."""
    now_iso = datetime.now().isoformat(timespec="seconds")
    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO pending_approvals (
                approval_id, thread_id, tool_name, payload_hash, preview_json, arguments_json, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?, ?);
            """,
            (
                preview.approval_id,
                thread_id,
                preview.tool_name,
                preview.payload_hash,
                json.dumps(preview.model_dump(), default=str),
                json.dumps(arguments, default=str),
                now_iso,
                now_iso,
            ),
        )


def update_pending_approval_status(approval_id: str, status: str) -> None:
    """Update persisted pending_approvals status (APPROVED / REJECTED / STALE)."""
    now_iso = datetime.now().isoformat(timespec="seconds")
    with get_db_connection() as conn:
        conn.execute(
            "UPDATE pending_approvals SET status = ?, updated_at = ? WHERE approval_id = ?;",
            (status, now_iso, approval_id),
        )


def _sanitize_last_ai_message(state: AgentState, note: str) -> list[AIMessage]:
    """Strip unexecuted tool_calls from the last AIMessage so future LLM turns stay valid."""
    if not state.messages:
        return [AIMessage(content=note)]
    last_msg = state.messages[-1]
    msg_id = getattr(last_msg, "id", None)
    return [AIMessage(content=note, id=msg_id)]


def hitl_approval_gate(
    state: AgentState,
) -> Command[Literal["execution_tools", "execution_agent", "__end__"]]:
    """Validate proposed write, persist preview, pause for approval, and re-validate on resume (D4)."""
    pending_calls = state.execution_agent.tool_calls
    if not pending_calls:
        return Command(goto=END)

    tc = pending_calls[0]
    validator = ALL_PREVIEW_VALIDATORS.get(tc.name)
    if not validator:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"Unsupported execution tool '{tc.name}'.",
                        tool_call_id=tc.id or "call_0",
                    )
                ]
            },
            goto="execution_agent",
        )

    # On LangGraph resume, reuse the persisted PENDING preview so D4 re-validation runs *after* interrupt().
    with get_db_connection() as conn:
        existing_row = conn.execute(
            """
            SELECT preview_json FROM pending_approvals
            WHERE thread_id = ? AND tool_name = ? AND status = 'PENDING'
            ORDER BY created_at DESC LIMIT 1;
            """,
            (state.thread_id, tc.name),
        ).fetchone()

    if existing_row:
        preview = ActionPreview(**json.loads(existing_row["preview_json"]))
    else:
        try:
            summary, validated = validator(tc.arguments)
        except Exception as exc:
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content=f"Validation failed (no preview created, no changes saved): {exc}",
                            tool_call_id=tc.id or "call_0",
                        )
                    ]
                },
                goto="execution_agent",
            )

        preview = build_action_preview(
            thread_id=state.thread_id,
            tool_name=tc.name,
            summary=summary,
            validated=validated,
        )
        save_pending_approval(state.thread_id, preview, tc.arguments)

    decision = interrupt(preview.model_dump())

    if isinstance(decision, dict) and decision.get("approved") is True:
        supplied_hash = decision.get("payload_hash")
        if supplied_hash and supplied_hash != preview.payload_hash:
            update_pending_approval_status(preview.approval_id, "STALE")
            msg = "Approval refused: preview hash mismatch. Warehouse data remains unchanged."
            return Command(
                update={
                    "messages": _sanitize_last_ai_message(state, msg),
                    "pending_preview": None,
                    "answer": msg,
                    "execution_agent": {"iterations": state.execution_agent.iterations, "tool_calls": [], "final_answer": True},
                },
                goto=END,
            )

        # D4: Re-validate every rule against current SQLite data at approval time
        try:
            fresh_summary, fresh_validated = validator(tc.arguments)
        except Exception as exc:
            update_pending_approval_status(preview.approval_id, "STALE")
            msg = f"Approval refused: warehouse state changed while waiting ({exc}). No changes were saved."
            return Command(
                update={
                    "messages": _sanitize_last_ai_message(state, msg),
                    "pending_preview": None,
                    "answer": msg,
                    "execution_agent": {"iterations": state.execution_agent.iterations, "tool_calls": [], "final_answer": True},
                },
                goto=END,
            )

        fresh_hash = compute_payload_hash(tc.name, fresh_validated)
        if fresh_hash != preview.payload_hash:
            update_pending_approval_status(preview.approval_id, "STALE")
            refreshed = build_action_preview(
                thread_id=state.thread_id,
                tool_name=tc.name,
                summary=fresh_summary,
                validated=fresh_validated,
            )
            save_pending_approval(state.thread_id, refreshed, tc.arguments)
            second_decision = interrupt(refreshed.model_dump())
            if not (isinstance(second_decision, dict) and second_decision.get("approved") is True):
                update_pending_approval_status(refreshed.approval_id, "REJECTED")
                record_rejected_action(tool_name=tc.name, agent_name="execution_agent", payload=tc.arguments, trace_id=state.trace_id)
                rej_msg = "Action rejected by manager. All warehouse business data remains unchanged."
                return Command(
                    update={
                        "messages": _sanitize_last_ai_message(state, rej_msg),
                        "pending_preview": None,
                        "answer": rej_msg,
                        "execution_agent": {"iterations": state.execution_agent.iterations, "tool_calls": [], "final_answer": True},
                    },
                    goto=END,
                )
            preview = refreshed

        return Command(
            update={"pending_preview": preview},
            goto="execution_tools",
        )

    update_pending_approval_status(preview.approval_id, "REJECTED")
    record_rejected_action(
        tool_name=tc.name,
        agent_name="execution_agent",
        payload=tc.arguments,
        trace_id=state.trace_id,
    )
    rejection_msg = "Action rejected by manager. All warehouse business data remains unchanged."
    return Command(
        update={
            "messages": _sanitize_last_ai_message(state, rejection_msg),
            "pending_preview": None,
            "answer": rejection_msg,
            "execution_agent": {
                "iterations": state.execution_agent.iterations,
                "tool_calls": [],
                "final_answer": True,
            },
        },
        goto=END,
    )


def execution_tools_node(state: AgentState) -> dict:
    """Execute the approved tool call using its generated idempotency_key."""
    preview = state.pending_preview
    pending_calls = state.execution_agent.tool_calls
    if not pending_calls:
        return {"pending_preview": None}

    tc = pending_calls[0]
    runner = ALL_GUARDED_RUNNERS.get(tc.name)
    if not runner:
        return {
            "messages": [
                ToolMessage(
                    content=f"Error: unknown execution tool '{tc.name}'.",
                    tool_call_id=tc.id or "call_0",
                )
            ],
            "pending_preview": None,
        }

    idem_key = preview.idempotency_key if preview else f"{state.thread_id}:{tc.id}"
    try:
        result = runner(**tc.arguments, idempotency_key=idem_key, trace_id=state.trace_id)
        if preview:
            update_pending_approval_status(preview.approval_id, "APPROVED")
        content = json.dumps(result)
    except ToolExecutionError as exc:
        if preview:
            update_pending_approval_status(preview.approval_id, "STALE")
        content = json.dumps({"status": "ERROR", "error": str(exc), "persisted": False})

    return {
        "messages": [ToolMessage(content=content, tool_call_id=tc.id or "call_0")],
        "pending_preview": None,
        "execution_agent": {
            "iterations": state.execution_agent.iterations,
            "tool_calls": [],
            "final_answer": False,
        },
    }
