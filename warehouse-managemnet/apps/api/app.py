"""FastAPI application entrypoint for the Warehouse Manager Copilot."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from apps.api.routes.agent_route import agent_router
from apps.api.routes.audit_route import audit_router
from apps.api.routes.hitl_route import hitl_router
from apps.services.stores.sqlite_db.seed import ensure_database_current


@asynccontextmanager
async def _lifespan(_: FastAPI):
    ensure_database_current()
    yield


app = FastAPI(
    title="Warehouse Manager Copilot API",
    version="0.1.0",
    description="Multi-agent warehouse insights and approval-gated task execution API.",
    lifespan=_lifespan,
)

app.include_router(agent_router)
app.include_router(hitl_router)
app.include_router(audit_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Basic readiness check."""
    return {"status": "ok"}
