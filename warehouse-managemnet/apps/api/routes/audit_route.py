"""Read-only inspection endpoints for tasks and audit logs."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from apps.services.stores.sqlite_db.database import get_db_connection

audit_router = APIRouter(prefix="/audit", tags=["audit"])


@audit_router.get("/logs")
def list_audit_logs(limit: int = 25) -> list[dict[str, Any]]:
    """Return recent agent/tool audit log entries."""
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?;",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


@audit_router.get("/tasks")
def list_tasks(limit: int = 25) -> list[dict[str, Any]]:
    """Return persisted warehouse tasks for live verification."""
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?;",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
