"""Shared SQLite validation and persistence helpers across mock warehouse systems."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any
from uuid import uuid4


def resolve_staff_member(conn: sqlite3.Connection, owner_query: str) -> dict[str, Any]:
    """Resolve an active staff member by exact ID or unambiguous name match."""
    q = owner_query.strip()
    row = conn.execute(
        "SELECT staff_id, name, role, active FROM staff WHERE UPPER(staff_id) = UPPER(?);",
        (q,),
    ).fetchone()
    if row:
        if not row["active"]:
            raise ValueError(f"Staff member {row['staff_id']} ({row['name']}) is inactive.")
        return dict(row)

    matches = conn.execute(
        "SELECT staff_id, name, role, active FROM staff WHERE LOWER(name) LIKE LOWER(?) AND active = 1;",
        (f"%{q}%",),
    ).fetchall()
    if not matches:
        raise ValueError(f"No active staff member matched '{owner_query}'.")
    if len(matches) > 1:
        names = ", ".join(f"{m['name']} ({m['staff_id']})" for m in matches)
        raise ValueError(f"Ambiguous staff name '{owner_query}'. Matches: {names}")
    return dict(matches[0])


def assert_sku_exists(conn: sqlite3.Connection, sku_id: str) -> dict[str, Any]:
    """Ensure sku_id exists and return its metadata."""
    row = conn.execute("SELECT sku_id, name, min_stock_level, unit FROM skus WHERE sku_id = ?;", (sku_id,)).fetchone()
    if not row:
        raise ValueError(f"Unknown SKU '{sku_id}'.")
    return dict(row)


def assert_bin_in_warehouse(
    conn: sqlite3.Connection,
    bin_id: str,
    warehouse_id: str,
    allowed_types: set[str] | None = None,
    required_free_capacity: int = 0,
) -> dict[str, Any]:
    """Validate bin existence, warehouse ownership, optional bin_type, and free capacity."""
    row = conn.execute("SELECT * FROM bins WHERE bin_id = ?;", (bin_id,)).fetchone()
    if not row:
        raise ValueError(f"Unknown bin '{bin_id}'.")
    if row["warehouse_id"] != warehouse_id:
        raise ValueError(f"Bin '{bin_id}' is in warehouse {row['warehouse_id']}, outside {warehouse_id}.")
    if allowed_types and row["bin_type"] not in allowed_types:
        allowed = ", ".join(sorted(allowed_types))
        raise ValueError(f"Bin '{bin_id}' must be of type [{allowed}] (got {row['bin_type']}).")
    free_cap = int(row["capacity_units"]) - int(row["occupied_units"])
    if required_free_capacity > free_cap:
        raise ValueError(
            f"Bin '{bin_id}' only has {free_cap} units of free capacity (requested {required_free_capacity})."
        )
    result = dict(row)
    result["free_capacity"] = free_cap
    return result


def get_sku_available_qty(
    conn: sqlite3.Connection,
    sku_id: str,
    warehouse_id: str = "WH-01",
    bin_id: str | None = None,
) -> int:
    """Return unreserved passed stock for sku_id in warehouse_id (optionally filtered by bin_id)."""
    if bin_id:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(ib.on_hand_qty - ib.reserved_qty), 0) AS avail
            FROM inventory_batches ib
            JOIN bins b ON b.bin_id = ib.bin_id
            WHERE b.warehouse_id = ? AND ib.bin_id = ? AND ib.sku_id = ? AND ib.qc_status = 'PASSED';
            """,
            (warehouse_id, bin_id, sku_id),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(ib.on_hand_qty - ib.reserved_qty), 0) AS avail
            FROM inventory_batches ib
            JOIN bins b ON b.bin_id = ib.bin_id
            WHERE b.warehouse_id = ? AND ib.sku_id = ? AND ib.qc_status = 'PASSED';
            """,
            (warehouse_id, sku_id),
        ).fetchone()
    return int(row["avail"])


def insert_task(
    conn: sqlite3.Connection,
    *,
    task_type: str,
    owner_staff_id: str,
    owner_name: str,
    priority: str = "NORMAL",
    ref_id: str | None = None,
    sku_id: str | None = None,
    source_bin_id: str | None = None,
    dest_bin_id: str | None = None,
    qty: int | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Persist a new task row and return a uniform reference dict."""
    task_id = f"TASK-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO tasks (
            task_id, task_type, ref_id, sku_id, source_bin_id, dest_bin_id,
            qty, owner_staff_id, priority, status, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            task_id,
            task_type,
            ref_id,
            sku_id,
            source_bin_id,
            dest_bin_id,
            qty,
            owner_staff_id,
            priority,
            "OPEN",
            notes,
            now_iso,
            now_iso,
        ),
    )
    return {
        "reference_id": task_id,
        "task_type": task_type,
        "status": "OPEN",
        "ref_id": ref_id,
        "sku_id": sku_id,
        "source_bin_id": source_bin_id,
        "dest_bin_id": dest_bin_id,
        "qty": qty,
        "owner_staff_id": owner_staff_id,
        "owner_name": owner_name,
        "priority": priority,
        "created_at": now_iso,
    }


def insert_stock_request(
    conn: sqlite3.Connection,
    *,
    request_type: str,
    sku_id: str,
    qty: int,
    reason: str,
    batch_id: str | None = None,
    source_bin_id: str | None = None,
    dest_warehouse_id: str | None = None,
    dest_bin_id: str | None = None,
) -> dict[str, Any]:
    """Persist a tracked stock request (ADJUSTMENT, QUARANTINE, DISPOSAL, TRANSFER)."""
    req_id = f"REQ-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO stock_requests (
            request_id, request_type, sku_id, batch_id, source_bin_id,
            dest_warehouse_id, dest_bin_id, qty, reason, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            req_id,
            request_type,
            sku_id,
            batch_id,
            source_bin_id,
            dest_warehouse_id,
            dest_bin_id,
            qty,
            reason,
            "SUBMITTED",
            now_iso,
        ),
    )
    return {
        "reference_id": req_id,
        "request_type": request_type,
        "status": "SUBMITTED",
        "sku_id": sku_id,
        "batch_id": batch_id,
        "source_bin_id": source_bin_id,
        "dest_warehouse_id": dest_warehouse_id,
        "dest_bin_id": dest_bin_id,
        "qty": qty,
        "reason": reason,
        "created_at": now_iso,
    }


def validate_dock_slot(
    conn: sqlite3.Connection,
    *,
    dock_id: str,
    expected_dock_type: str,
    slot_start: str,
    slot_end: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate dock existence, WH-01 ownership, type, ISO slot window, and zero overlap."""
    dock = conn.execute("SELECT * FROM docks WHERE dock_id = ?;", (dock_id,)).fetchone()
    if not dock:
        raise ValueError(f"Unknown dock '{dock_id}'.")
    if dock["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Dock '{dock_id}' is outside managed warehouse {managed_warehouse_id}.")
    if dock["dock_type"] != expected_dock_type:
        raise ValueError(f"Dock '{dock_id}' is {dock['dock_type']}, expected {expected_dock_type}.")

    try:
        start_dt = datetime.fromisoformat(slot_start)
        end_dt = datetime.fromisoformat(slot_end)
    except ValueError as exc:
        raise ValueError("slot_start and slot_end must be valid ISO timestamps (YYYY-MM-DDTHH:MM:SS).") from exc
    if end_dt <= start_dt:
        raise ValueError("slot_end must be after slot_start.")

    overlap = conn.execute(
        """
        SELECT appointment_id, slot_start, slot_end FROM dock_appointments
        WHERE dock_id = ? AND status = 'SCHEDULED'
          AND slot_start < ? AND slot_end > ?;
        """,
        (dock_id, end_dt.isoformat(timespec="seconds"), start_dt.isoformat(timespec="seconds")),
    ).fetchone()
    if overlap:
        raise ValueError(
            f"Dock '{dock_id}' already has appointment {overlap['appointment_id']} "
            f"({overlap['slot_start']} to {overlap['slot_end']})."
        )

    return {
        "dock_id": dock_id,
        "dock_type": expected_dock_type,
        "slot_start": start_dt.isoformat(timespec="seconds"),
        "slot_end": end_dt.isoformat(timespec="seconds"),
    }


def book_dock_appointment(
    conn: sqlite3.Connection,
    *,
    dock_id: str,
    ref_type: str,
    ref_id: str,
    slot_start: str,
    slot_end: str,
) -> dict[str, Any]:
    """Insert a SCHEDULED dock appointment and return reference details."""
    appt_id = f"APT-{uuid4().hex[:6].upper()}"
    conn.execute(
        """
        INSERT INTO dock_appointments (appointment_id, dock_id, ref_type, ref_id, slot_start, slot_end, status)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (appt_id, dock_id, ref_type, ref_id, slot_start, slot_end, "SCHEDULED"),
    )
    return {
        "reference_id": appt_id,
        "dock_id": dock_id,
        "ref_type": ref_type,
        "ref_id": ref_id,
        "slot_start": slot_start,
        "slot_end": slot_end,
        "status": "SCHEDULED",
    }
