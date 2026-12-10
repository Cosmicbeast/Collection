"""Chat endpoint invoking the multi-agent Warehouse Copilot graph."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from apps.api.dependencies.dependencies import AppDependencies, get_app_dependencies
from apps.api.models.schema import AgentApiResponse, ChatRequest

agent_router = APIRouter(prefix="/agent", tags=["agent"])


@agent_router.post("/chat", response_model=AgentApiResponse)
def chat_endpoint(
    payload: ChatRequest,
    deps: AppDependencies = Depends(get_app_dependencies),
) -> AgentApiResponse:
    """Send a manager message to the Coordinator and return either an answer or a pending approval preview."""
    try:
        result = deps.graph.chat(
            thread_id=payload.thread_id,
            message=payload.message,
            trace_id=f"TRC-{uuid4().hex[:8].upper()}",
        )
        return AgentApiResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
