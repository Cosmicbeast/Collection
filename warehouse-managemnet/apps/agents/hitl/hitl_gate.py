"""Universal Human-In-The-Loop (HITL) approval gate and guarded tool executor."""

from __future__ import annotations

import json
from typing import Literal
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.graph import END
from langgraph.types import Command, interrupt

from apps.agents.models.agents_state import AgentState
from apps.agents.models.schemas import ActionPreview
from apps.agents.tools.guardrails import ToolExecutionError, record_rejected_action
from apps.agents.tools.inventory_tools import GUARDED_RUNNERS, PREVIEW_VALIDATORS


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
    """Validate proposed write, pause for manager approval, and route on decision."""
    pending_calls = state.execution_agent.tool_calls
    if not pending_calls:
        return Command(goto=END)

    tc = pending_calls[0]
    validator = PREVIEW_VALIDATORS.get(tc.name)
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

    try:
        validated = validator(tc.arguments)
    except Exception as exc:
        # Validation failed before approval; let ExecutionAgent inform or clarify with the user.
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

    approval_id = f"APR-{uuid4().hex[:8].upper()}"
    idempotency_key = f"{state.thread_id}:{approval_id}"
    preview = ActionPreview(
        approval_id=approval_id,
        tool_name=tc.name,
        summary=(
            f"Create replenishment task: move {validated['qty']} {validated['unit']} of "
            f"{validated['sku_id']} ({validated['sku_name']}) from {validated['source_bin_id']} "
            f"to {validated['dest_bin_id']}, assigned to {validated['owner_name']} ({validated['owner_staff_id']})."
        ),
        details=validated,
        idempotency_key=idempotency_key,
    )

    decision = interrupt(preview.model_dump())

    if isinstance(decision, dict) and decision.get("approved") is True:
        return Command(
            update={"pending_preview": preview},
            goto="execution_tools",
        )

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
    runner = GUARDED_RUNNERS.get(tc.name)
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
        content = json.dumps(result)
    except ToolExecutionError as exc:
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
