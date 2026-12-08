"""Centralized safety guardrails: warehouse scope, idempotency, audit logging, and failure simulation."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from apps.helpers.config import get_settings
from apps.services.stores.sqlite_db.database import get_db_connection


class ToolExecutionError(RuntimeError):
    """Raised when a guarded mock system call fails validation or simulates an outage."""


def log_audit_event(
    conn: sqlite3.Connection,
    trace_id: str,
    agent_name: str,
    tool_name: str,
    payload: dict[str, Any],
    decision: str,
    status: str,
    reference_id: str | None = None,
) -> str:
    """Insert an immutable audit record for reads, approvals, rejections, and failures."""
    log_id = f"AUD-{uuid4().hex[:8].upper()}"
    conn.execute(
        """
        INSERT INTO audit_logs (
            log_id, trace_id, agent_name, tool_name, input_json,
            decision, status, reference_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            log_id,
            trace_id or "no-trace",
            agent_name,
            tool_name,
            json.dumps(payload, default=str),
            decision,
            status,
            reference_id,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    return log_id


def execute_guarded_read(
    tool_name: str,
    agent_name: str,
    payload: dict[str, Any],
    fn: Callable[[sqlite3.Connection], dict[str, Any]],
    db_path: Path | None = None,
    trace_id: str = "",
) -> dict[str, Any]:
    """Run a read-only query and log an AUTO_READ audit entry."""
    with get_db_connection(db_path) as conn:
        result = fn(conn)
        log_audit_event(
            conn=conn,
            trace_id=trace_id,
            agent_name=agent_name,
            tool_name=tool_name,
            payload=payload,
            decision="AUTO_READ",
            status="SUCCESS",
            reference_id=None,
        )
        return result


def execute_guarded_write(
    tool_name: str,
    agent_name: str,
    idempotency_key: str,
    payload: dict[str, Any],
    fn: Callable[[sqlite3.Connection], dict[str, Any]],
    db_path: Path | None = None,
    trace_id: str = "",
    simulate_failure: bool | None = None,
) -> dict[str, Any]:
    """Execute an approved write with idempotency deduplication, failure handling, and audit logging."""
    should_fail = get_settings().simulate_tool_failure if simulate_failure is None else simulate_failure
    if should_fail:
        with get_db_connection(db_path) as conn:
            log_audit_event(
                conn=conn,
                trace_id=trace_id,
                agent_name=agent_name,
                tool_name=tool_name,
                payload=payload,
                decision="FAILED",
                status="ERROR",
                reference_id=None,
            )
        raise ToolExecutionError(
            f"Mock system error while executing '{tool_name}'. No warehouse data was modified."
        )

    with get_db_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT reference_id, response_json FROM idempotency_keys WHERE idempotency_key = ?;",
            (idempotency_key,),
        ).fetchone()
        if existing:
            cached = json.loads(existing["response_json"])
            cached["idempotent_replay"] = True
            return cached

        try:
            result = fn(conn)
        except Exception as exc:
            log_audit_event(
                conn=conn,
                trace_id=trace_id,
                agent_name=agent_name,
                tool_name=tool_name,
                payload=payload,
                decision="FAILED",
                status="ERROR",
                reference_id=None,
            )
            raise ToolExecutionError(str(exc)) from exc

        ref_id = str(result.get("reference_id", ""))
        now_iso = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            """
            INSERT INTO idempotency_keys (idempotency_key, reference_id, response_json, created_at)
            VALUES (?, ?, ?, ?);
            """,
            (idempotency_key, ref_id, json.dumps(result, default=str), now_iso),
        )
        log_audit_event(
            conn=conn,
            trace_id=trace_id,
            agent_name=agent_name,
            tool_name=tool_name,
            payload=payload,
            decision="APPROVED",
            status="SUCCESS",
            reference_id=ref_id or None,
        )
        result["idempotent_replay"] = False
        return result


def record_rejected_action(
    tool_name: str,
    agent_name: str,
    payload: dict[str, Any],
    db_path: Path | None = None,
    trace_id: str = "",
) -> str:
    """Log a rejected action preview without touching any business tables."""
    with get_db_connection(db_path) as conn:
        return log_audit_event(
            conn=conn,
            trace_id=trace_id,
            agent_name=agent_name,
            tool_name=tool_name,
            payload=payload,
            decision="REJECTED",
            status="REJECTED",
            reference_id=None,
        )
