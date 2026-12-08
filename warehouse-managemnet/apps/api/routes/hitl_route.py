"""HITL approval/rejection resume endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from apps.api.dependencies.dependencies import AppDependencies, get_app_dependencies
from apps.api.models.schema import AgentApiResponse, HitlRequest

hitl_router = APIRouter(prefix="/hitl", tags=["hitl"])


@hitl_router.post("", response_model=AgentApiResponse)
def hitl_endpoint(
    payload: HitlRequest,
    deps: AppDependencies = Depends(get_app_dependencies),
) -> AgentApiResponse:
    """Resume a paused execution action with manager approval or rejection."""
    try:
        result = deps.graph.resume_hitl(
            thread_id=payload.thread_id,
            approved=payload.approved,
        )
        return AgentApiResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
