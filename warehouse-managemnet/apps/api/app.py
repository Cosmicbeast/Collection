"""FastAPI application entrypoint for the Warehouse Manager Copilot."""

from __future__ import annotations

from fastapi import FastAPI

from apps.api.routes.agent_route import agent_router
from apps.api.routes.audit_route import audit_router
from apps.api.routes.hitl_route import hitl_router

app = FastAPI(
    title="Warehouse Manager Copilot API",
    version="0.1.0",
    description="Multi-agent warehouse insights and approval-gated task execution API.",
)

app.include_router(agent_router)
app.include_router(hitl_router)
app.include_router(audit_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Basic readiness check."""
    return {"status": "ok"}
