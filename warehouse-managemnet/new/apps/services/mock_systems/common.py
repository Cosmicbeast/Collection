"""Shared SQLite validation and persistence helpers across mock warehouse systems."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any
from uuid import uuid4


from apps.helpers.config import get_settings


def resolve_staff_member(
    conn: sqlite3.Connection,
    owner_query: str,
    require_available: bool = False,
    required_skill: str | None = None,
) -> dict[str, Any]:
    """D9: Resolve active staff by ID/name, blocking ON_LEAVE/off-shift/missing-skill."""
    q = owner_query.strip()
    row = conn.execute(
        "SELECT staff_id, name, role, skills, shift_name, active, availability FROM staff WHERE UPPER(staff_id) = UPPER(?);",
        (q,),
    ).fetchone()
    if row:
        member = dict(row)
    else:
        matches = conn.execute(
            "SELECT staff_id, name, role, skills, shift_name, active, availability FROM staff WHERE LOWER(name) LIKE LOWER(?) AND active = 1;",
            (f"%{q}%",),
        ).fetchall()
        if not matches:
            raise ValueError(f"No active staff member matched '{owner_query}'.")
        if len(matches) > 1:
            names = ", ".join(f"{m['name']} ({m['staff_id']})" for m in matches)
            raise ValueError(f"Ambiguous staff name '{owner_query}'. Matches: {names}")
        member = dict(matches[0])

    if not member["active"]:
        raise ValueError(f"Staff member {member['staff_id']} ({member['name']}) is inactive.")
    if require_available and member["availability"] != "AVAILABLE":
        raise ValueError(
            f"Staff member {member['staff_id']} ({member['name']}) is not available (status: {member['availability']})."
        )
    if required_skill:
        skills_set = {s.strip().upper() for s in str(member.get("skills", "")).split(",") if s.strip()}
        if required_skill.strip().upper() not in skills_set and "SUPERVISOR" not in skills_set:
            raise ValueError(
                f"Staff member {member['staff_id']} ({member['name']}) lacks required skill '{required_skill}'."
            )
    return member


def get_staff_overload_warning(
    conn: sqlite3.Connection,
    staff_id: str,
    reference_date: str | None = None,
) -> str | None:
    """D9: Return a warning string if staff is already overloaded (warn-only, do not block)."""
    target_date = reference_date or get_settings().effective_today.isoformat()
    row = conn.execute(
        """
        SELECT shift_id, shift_name, capacity_hours, assigned_hours, status
        FROM shifts
        WHERE staff_id = ? AND shift_date = ?
        LIMIT 1;
        """,
        (staff_id, target_date),
    ).fetchone()
    if row and (row["status"] == "OVERLOADED" or float(row["assigned_hours"]) >= float(row["capacity_hours"])):
        return (
            f"Warning: {staff_id} is already overloaded on {row['shift_name']} shift "
            f"({row['assigned_hours']}h / {row['capacity_hours']}h capacity)."
        )
    return None


def assert_sku_exists(conn: sqlite3.Connection, sku_id: str) -> dict[str, Any]:
    """Ensure sku_id exists and return its metadata."""
    row = conn.execute("SELECT sku_id, name, min_stock_level, unit FROM skus WHERE sku_id = ?;", (sku_id,)).fetchone()
    if not row:
        raise ValueError(f"Unknown SKU '{sku_id}'.")
    return dict(row)


def assert_zone_not_blocked(
    conn: sqlite3.Connection,
    warehouse_id: str,
    zone: str,
) -> None:
    """Reject operational moves into or out of a safety/maintenance-blocked zone."""
    z = conn.execute(
        "SELECT zone_name, is_blocked FROM zones WHERE warehouse_id = ? AND zone_id = ?;",
        (warehouse_id, zone),
    ).fetchone()
    if z and int(z["is_blocked"]) == 1:
        raise ValueError(f"Zone '{zone}' ({z['zone_name']}) is currently blocked due to a safety/maintenance lock.")


def assert_bin_in_warehouse(
    conn: sqlite3.Connection,
    bin_id: str,
    warehouse_id: str,
    allowed_types: set[str] | None = None,
    required_free_capacity: int = 0,
    check_blocked: bool = True,
) -> dict[str, Any]:
    """Validate bin existence, warehouse ownership, optional bin_type, block state, and free capacity."""
    row = conn.execute("SELECT * FROM bins WHERE bin_id = ?;", (bin_id,)).fetchone()
    if not row:
        raise ValueError(f"Unknown bin '{bin_id}'.")
    if row["warehouse_id"] != warehouse_id:
        raise ValueError(f"Bin '{bin_id}' is in warehouse {row['warehouse_id']}, outside {warehouse_id}.")
    if check_blocked:
        assert_zone_not_blocked(conn, row["warehouse_id"], row["zone"])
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
            LEFT JOIN zones z ON z.zone_id = b.zone AND z.warehouse_id = b.warehouse_id
            WHERE b.warehouse_id = ? AND ib.bin_id = ? AND ib.sku_id = ?
              AND ib.qc_status = 'PASSED' AND COALESCE(z.is_blocked, 0) = 0;
            """,
            (warehouse_id, bin_id, sku_id),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(ib.on_hand_qty - ib.reserved_qty), 0) AS avail
            FROM inventory_batches ib
            JOIN bins b ON b.bin_id = ib.bin_id
            LEFT JOIN zones z ON z.zone_id = b.zone AND z.warehouse_id = b.warehouse_id
            WHERE b.warehouse_id = ? AND ib.sku_id = ?
              AND ib.qc_status = 'PASSED' AND COALESCE(z.is_blocked, 0) = 0;
            """,
            (warehouse_id, sku_id),
        ).fetchone()
    return int(row["avail"])


def adjust_bin_occupancy(conn: sqlite3.Connection, bin_id: str, delta: int) -> dict[str, int]:
    """Atomically increment or decrement bins.occupied_units within [0, capacity_units]."""
    row = conn.execute(
        "SELECT capacity_units, occupied_units FROM bins WHERE bin_id = ?;",
        (bin_id,),
    ).fetchone()
    if not row:
        raise ValueError(f"Unknown bin '{bin_id}'.")
    cap = int(row["capacity_units"])
    before = int(row["occupied_units"])
    after = before + delta
    if after < 0:
        raise ValueError(f"Bin '{bin_id}' occupancy cannot drop below 0 (current {before}, delta {delta}).")
    if after > cap:
        raise ValueError(f"Bin '{bin_id}' capacity {cap} exceeded (current {before}, delta {delta}).")
    conn.execute("UPDATE bins SET occupied_units = ? WHERE bin_id = ?;", (after, bin_id))
    return {"before": before, "after": after, "capacity": cap}


def _add_to_dest_batch(
    conn: sqlite3.Connection,
    *,
    sku_id: str,
    dest_bin_id: str,
    qty: int,
    qc_status: str = "PASSED",
    expiry_date: str | None = None,
) -> None:
    """Credit qty into an existing matching batch in dest_bin_id or create a new batch row."""
    existing = conn.execute(
        """
        SELECT batch_id FROM inventory_batches
        WHERE sku_id = ? AND bin_id = ? AND qc_status = ?
        ORDER BY received_date DESC, batch_id DESC LIMIT 1;
        """,
        (sku_id, dest_bin_id, qc_status),
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE inventory_batches SET on_hand_qty = on_hand_qty + ? WHERE batch_id = ?;",
            (qty, existing["batch_id"]),
        )
        return
    new_batch_id = f"BAT-{uuid4().hex[:6].upper()}"
    today_iso = get_settings().effective_today.isoformat()
    conn.execute(
        """
        INSERT INTO inventory_batches (
            batch_id, sku_id, bin_id, on_hand_qty, reserved_qty, received_date, expiry_date, qc_status
        ) VALUES (?, ?, ?, ?, 0, ?, ?, ?);
        """,
        (new_batch_id, sku_id, dest_bin_id, qty, today_iso, expiry_date, qc_status),
    )


def transfer_sku_stock(
    conn: sqlite3.Connection,
    *,
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    allow_unbatched_source: bool = False,
) -> dict[str, Any]:
    """Move qty units of sku_id between bins, updating both bins.occupied_units and inventory_batches."""
    src_occ = adjust_bin_occupancy(conn, source_bin_id, -qty)
    dst_occ = adjust_bin_occupancy(conn, dest_bin_id, qty)

    remaining = qty
    src_batches = conn.execute(
        """
        SELECT batch_id, on_hand_qty, reserved_qty, expiry_date
        FROM inventory_batches
        WHERE sku_id = ? AND bin_id = ? AND qc_status = 'PASSED' AND (on_hand_qty - reserved_qty) > 0
        ORDER BY received_date ASC, batch_id ASC;
        """,
        (sku_id, source_bin_id),
    ).fetchall()
    last_expiry: str | None = None
    for b in src_batches:
        if remaining <= 0:
            break
        avail = int(b["on_hand_qty"]) - int(b["reserved_qty"])
        take = min(remaining, avail)
        conn.execute(
            "UPDATE inventory_batches SET on_hand_qty = on_hand_qty - ? WHERE batch_id = ?;",
            (take, b["batch_id"]),
        )
        remaining -= take
        last_expiry = b["expiry_date"]

    if remaining > 0 and not allow_unbatched_source:
        raise ValueError(f"Insufficient unreserved batch stock for {sku_id} in {source_bin_id}.")

    _add_to_dest_batch(conn, sku_id=sku_id, dest_bin_id=dest_bin_id, qty=qty, qc_status="PASSED", expiry_date=last_expiry)
    return {"source": src_occ, "dest": dst_occ}


def apply_batch_quarantine_or_disposal(
    conn: sqlite3.Connection,
    *,
    batch_id: str,
    action_type: str,
    qty: int,
    quarantine_bin_id: str = "BIN-QRN-01",
) -> dict[str, Any]:
    """Move quarantined qty to BIN-QRN-01 (flagging has_quarantine=1) or dispose qty from stock and bin."""
    row = conn.execute(
        "SELECT batch_id, sku_id, bin_id, on_hand_qty, reserved_qty, expiry_date FROM inventory_batches WHERE batch_id = ?;",
        (batch_id,),
    ).fetchone()
    if not row:
        raise ValueError(f"Unknown batch '{batch_id}'.")
    unreserved = int(row["on_hand_qty"]) - int(row["reserved_qty"])
    if qty > unreserved:
        raise ValueError(f"Insufficient unreserved stock in '{batch_id}'.")

    src_occ = adjust_bin_occupancy(conn, row["bin_id"], -qty)
    new_on_hand = int(row["on_hand_qty"]) - qty
    if new_on_hand == 0 and int(row["reserved_qty"]) == 0 and action_type == "DISPOSAL":
        conn.execute(
            "UPDATE inventory_batches SET on_hand_qty = 0, qc_status = 'DISPOSED' WHERE batch_id = ?;",
            (batch_id,),
        )
    else:
        conn.execute(
            "UPDATE inventory_batches SET on_hand_qty = ? WHERE batch_id = ?;",
            (new_on_hand, batch_id),
        )

    dst_occ = None
    if action_type == "QUARANTINE":
        dst_occ = adjust_bin_occupancy(conn, quarantine_bin_id, qty)
        _add_to_dest_batch(
            conn,
            sku_id=row["sku_id"],
            dest_bin_id=quarantine_bin_id,
            qty=qty,
            qc_status="QUARANTINED",
            expiry_date=row["expiry_date"],
        )
        conn.execute("UPDATE bins SET has_quarantine = 1 WHERE bin_id = ?;", (quarantine_bin_id,))
    return {"source": src_occ, "dest": dst_occ}


def apply_stock_count_adjustment(
    conn: sqlite3.Connection,
    *,
    count_id: str,
    sku_id: str,
    bin_id: str,
    delta: int,
) -> dict[str, int]:
    """Apply verified stock count delta to inventory_batches, bins.occupied_units, and clear has_discrepancy."""
    occ = adjust_bin_occupancy(conn, bin_id, delta)
    if delta > 0:
        _add_to_dest_batch(conn, sku_id=sku_id, dest_bin_id=bin_id, qty=delta, qc_status="PASSED")
    else:
        need = abs(delta)
        batches = conn.execute(
            """
            SELECT batch_id, on_hand_qty, reserved_qty
            FROM inventory_batches
            WHERE sku_id = ? AND bin_id = ? AND qc_status = 'PASSED' AND (on_hand_qty - reserved_qty) > 0
            ORDER BY received_date ASC, batch_id ASC;
            """,
            (sku_id, bin_id),
        ).fetchall()
        for b in batches:
            if need <= 0:
                break
            avail = int(b["on_hand_qty"]) - int(b["reserved_qty"])
            take = min(need, avail)
            conn.execute("UPDATE inventory_batches SET on_hand_qty = on_hand_qty - ? WHERE batch_id = ?;", (take, b["batch_id"]))
            need -= take
        if need > 0:
            raise ValueError(f"Cannot reduce {sku_id} in {bin_id} by {abs(delta)} without infringing reserved stock.")
    conn.execute("UPDATE stock_counts SET verified = 1 WHERE count_id = ?;", (count_id,))
    conn.execute("UPDATE bins SET has_discrepancy = 0 WHERE bin_id = ?;", (bin_id,))
    return occ


def reserve_sku_stock(conn: sqlite3.Connection, *, sku_id: str, qty: int, warehouse_id: str = "WH-01") -> str | None:
    """Reserve qty of sku_id FIFO across non-blocked WH-01 PASSED batches."""
    remaining = qty
    first_bin: str | None = None
    rows = conn.execute(
        """
        SELECT ib.batch_id, ib.bin_id, (ib.on_hand_qty - ib.reserved_qty) AS avail
        FROM inventory_batches ib
        JOIN bins b ON b.bin_id = ib.bin_id
        LEFT JOIN zones z ON z.zone_id = b.zone AND z.warehouse_id = b.warehouse_id
        WHERE b.warehouse_id = ? AND ib.sku_id = ? AND ib.qc_status = 'PASSED'
          AND COALESCE(z.is_blocked, 0) = 0 AND (ib.on_hand_qty - ib.reserved_qty) > 0
        ORDER BY CASE WHEN b.bin_type = 'PICKING' THEN 0 ELSE 1 END, ib.received_date ASC, ib.batch_id ASC;
        """,
        (warehouse_id, sku_id),
    ).fetchall()
    for r in rows:
        if remaining <= 0:
            break
        take = min(remaining, int(r["avail"]))
        conn.execute("UPDATE inventory_batches SET reserved_qty = reserved_qty + ? WHERE batch_id = ?;", (take, r["batch_id"]))
        remaining -= take
        if first_bin is None:
            first_bin = r["bin_id"]
    if remaining > 0:
        raise ValueError(f"Insufficient unreserved stock for {sku_id} in {warehouse_id}.")
    return first_bin


def consume_outbound_sku_stock(conn: sqlite3.Connection, *, sku_id: str, qty: int, warehouse_id: str = "WH-01") -> None:
    """Deduct dispatched outbound qty from inventory_batches and bins.occupied_units."""
    remaining = qty
    rows = conn.execute(
        """
        SELECT ib.batch_id, ib.bin_id, ib.on_hand_qty, ib.reserved_qty, b.occupied_units
        FROM inventory_batches ib
        JOIN bins b ON b.bin_id = ib.bin_id
        WHERE b.warehouse_id = ? AND ib.sku_id = ? AND ib.qc_status = 'PASSED' AND ib.on_hand_qty > 0
        ORDER BY CASE WHEN ib.reserved_qty > 0 THEN 0 ELSE 1 END,
                 CASE WHEN b.bin_type = 'PICKING' THEN 0 ELSE 1 END,
                 ib.received_date ASC;
        """,
        (warehouse_id, sku_id),
    ).fetchall()
    for r in rows:
        if remaining <= 0:
            break
        take = min(remaining, int(r["on_hand_qty"]))
        res_deduct = min(take, int(r["reserved_qty"]))
        conn.execute(
            "UPDATE inventory_batches SET on_hand_qty = on_hand_qty - ?, reserved_qty = reserved_qty - ? WHERE batch_id = ?;",
            (take, res_deduct, r["batch_id"]),
        )
        bin_occ = conn.execute("SELECT occupied_units FROM bins WHERE bin_id = ?;", (r["bin_id"],)).fetchone()["occupied_units"]
        bin_deduct = min(take, int(bin_occ))
        if bin_deduct > 0:
            adjust_bin_occupancy(conn, r["bin_id"], -bin_deduct)
        remaining -= take


def set_bin_discrepancy_flag(conn: sqlite3.Connection, bin_id: str, flagged: bool = True) -> None:
    """Toggle has_discrepancy flag on a WH-01 bin."""
    conn.execute("UPDATE bins SET has_discrepancy = ? WHERE bin_id = ?;", (1 if flagged else 0, bin_id))


def sync_zone_block_for_location(
    conn: sqlite3.Connection,
    *,
    location_text: str,
    blocked: bool,
    warehouse_id: str = "WH-01",
) -> list[str]:
    """Block or conditionally unblock WH-01 zones referenced by location_text."""
    text_up = location_text.upper()
    matched_zones: set[str] = set()
    for z in conn.execute("SELECT zone_id, zone_name FROM zones WHERE warehouse_id = ?;", (warehouse_id,)).fetchall():
        if z["zone_id"].upper() in text_up or z["zone_name"].upper() in text_up:
            matched_zones.add(z["zone_id"])
    for b in conn.execute("SELECT bin_id, zone FROM bins WHERE warehouse_id = ?;", (warehouse_id,)).fetchall():
        if b["bin_id"].upper() in text_up:
            matched_zones.add(b["zone"])

    updated: list[str] = []
    for zid in sorted(matched_zones):
        if blocked:
            conn.execute("UPDATE zones SET is_blocked = 1 WHERE warehouse_id = ? AND zone_id = ?;", (warehouse_id, zid))
            updated.append(zid)
        else:
            # Keep blocked if another open/in-progress/escalated ticket still references this zone or its bins
            zone_bins = [
                r["bin_id"].upper()
                for r in conn.execute("SELECT bin_id FROM bins WHERE warehouse_id = ? AND zone = ?;", (warehouse_id, zid)).fetchall()
            ]
            open_tickets = conn.execute(
                "SELECT zone_or_equipment FROM tickets WHERE status IN ('OPEN', 'IN_PROGRESS', 'ESCALATED');"
            ).fetchall()
            still_referenced = any(
                zid.upper() in str(t["zone_or_equipment"]).upper()
                or any(bid in str(t["zone_or_equipment"]).upper() for bid in zone_bins)
                for t in open_tickets
            )
            if not still_referenced and zid != "Z-HAZ":
                conn.execute("UPDATE zones SET is_blocked = 0 WHERE warehouse_id = ? AND zone_id = ?;", (warehouse_id, zid))
                updated.append(zid)
    return updated


def assert_bin_single_sku(conn: sqlite3.Connection, bin_id: str, sku_id: str) -> None:
    """D12: Enforce 1 SKU per storage bin (multiple batches of the same SKU allowed)."""
    row = conn.execute(
        """
        SELECT DISTINCT sku_id FROM inventory_batches
        WHERE bin_id = ? AND on_hand_qty > 0 AND qc_status != 'DISPOSED' AND sku_id != ?
        LIMIT 1;
        """,
        (bin_id, sku_id),
    ).fetchone()
    if row:
        raise ValueError(f"Bin '{bin_id}' already holds SKU '{row['sku_id']}' (D12: one SKU per bin).")


def suggest_putaway_bin(
    conn: sqlite3.Connection,
    *,
    sku_id: str,
    qty: int,
    warehouse_id: str = "WH-01",
) -> str:
    """D19: Hybrid slotting — check home_pick_bin_id first, then same-SKU or empty reserve bin."""
    sku = conn.execute("SELECT home_pick_bin_id FROM skus WHERE sku_id = ?;", (sku_id,)).fetchone()
    if sku and sku["home_pick_bin_id"]:
        hb = conn.execute(
            """
            SELECT b.bin_id, (b.capacity_units - b.occupied_units) AS free_cap, COALESCE(z.is_blocked, 0) AS blk
            FROM bins b
            LEFT JOIN zones z ON z.zone_id = b.zone AND z.warehouse_id = b.warehouse_id
            WHERE b.bin_id = ? AND b.warehouse_id = ?;
            """,
            (sku["home_pick_bin_id"], warehouse_id),
        ).fetchone()
        if hb and int(hb["blk"]) == 0 and int(hb["free_cap"]) >= qty:
            return str(hb["bin_id"])

    # Dynamic reserve: same-SKU reserve bin first, then empty reserve bin
    same_sku = conn.execute(
        """
        SELECT b.bin_id
        FROM bins b
        JOIN inventory_batches ib ON ib.bin_id = b.bin_id
        LEFT JOIN zones z ON z.zone_id = b.zone AND z.warehouse_id = b.warehouse_id
        WHERE b.warehouse_id = ? AND b.bin_type = 'RESERVE' AND COALESCE(z.is_blocked, 0) = 0
          AND ib.sku_id = ? AND ib.on_hand_qty > 0 AND (b.capacity_units - b.occupied_units) >= ?
        LIMIT 1;
        """,
        (warehouse_id, sku_id, qty),
    ).fetchone()
    if same_sku:
        return str(same_sku["bin_id"])

    empty_res = conn.execute(
        """
        SELECT b.bin_id
        FROM bins b
        LEFT JOIN zones z ON z.zone_id = b.zone AND z.warehouse_id = b.warehouse_id
        WHERE b.warehouse_id = ? AND b.bin_type = 'RESERVE' AND COALESCE(z.is_blocked, 0) = 0
          AND b.occupied_units = 0 AND b.capacity_units >= ?
          AND NOT EXISTS (SELECT 1 FROM inventory_batches ib WHERE ib.bin_id = b.bin_id AND ib.on_hand_qty > 0)
        ORDER BY b.bin_id ASC LIMIT 1;
        """,
        (warehouse_id, qty),
    ).fetchone()
    if empty_res:
        return str(empty_res["bin_id"])
    raise ValueError(f"No available home pick bin or reserve bin with {qty} free capacity for {sku_id}.")


def emit_notification(
    conn: sqlite3.Connection,
    *,
    recipient: str,
    subject: str,
    payload: dict[str, Any],
) -> str:
    """D17: Record targeted mock notification when a person must act or know."""
    import json

    notif_id = f"NTF-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO notifications (notification_id, recipient, subject, payload_json, sent_at) VALUES (?, ?, ?, ?, ?);",
        (notif_id, recipient, subject, json.dumps(payload, default=str), now_iso),
    )
    return notif_id


def insert_task(
    conn: sqlite3.Connection,
    *,
    task_type: str,
    owner_staff_id: str,
    owner_name: str,
    priority: str = "NORMAL",
    description: str = "",
    due_date: str | None = None,
    ref_id: str | None = None,
    sku_id: str | None = None,
    source_bin_id: str | None = None,
    dest_bin_id: str | None = None,
    qty: int | None = None,
    notes: str = "",
    payload_json: str = "{}",
) -> dict[str, Any]:
    """Persist a new task row, emit assignee notification (D17), and return uniform reference dict."""
    task_id = f"TASK-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    resolved_due = due_date.strip()[:10] if due_date and due_date.strip() else get_settings().effective_today.isoformat()
    resolved_desc = description.strip() or notes.strip() or f"{task_type.replace('_', ' ').title()} task"
    conn.execute(
        """
        INSERT INTO tasks (
            task_id, task_type, ref_id, sku_id, source_bin_id, dest_bin_id,
            qty, description, payload_json, owner_staff_id, priority, due_date, status, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            task_id,
            task_type,
            ref_id,
            sku_id,
            source_bin_id,
            dest_bin_id,
            qty,
            resolved_desc,
            payload_json,
            owner_staff_id,
            priority,
            resolved_due,
            "OPEN",
            notes,
            now_iso,
            now_iso,
        ),
    )
    emit_notification(
        conn,
        recipient=owner_name,
        subject=f"New Task Assigned: {task_id} ({task_type})",
        payload={"task_id": task_id, "task_type": task_type, "description": resolved_desc, "due_date": resolved_due},
    )
    return {
        "reference_id": task_id,
        "task_type": task_type,
        "status": "OPEN",
        "description": resolved_desc,
        "due_date": resolved_due,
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


def assert_no_duplicate_dock_booking(
    conn: sqlite3.Connection,
    *,
    ref_type: str,
    ref_id: str,
) -> None:
    """Prevent double-booking a second active dock slot for the same delivery or outbound shipment."""
    existing = conn.execute(
        """
        SELECT appointment_id, dock_id, slot_start, slot_end
        FROM dock_appointments
        WHERE ref_type = ? AND ref_id = ? AND status = 'SCHEDULED';
        """,
        (ref_type, ref_id),
    ).fetchone()
    if existing:
        raise ValueError(
            f"{ref_type} '{ref_id}' already has an active dock booking {existing['appointment_id']} "
            f"at {existing['dock_id']} ({existing['slot_start']} to {existing['slot_end']})."
        )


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

    settings = get_settings()
    outside_hours = (
        start_dt.hour < settings.operating_start_hour
        or end_dt.hour > settings.operating_end_hour
        or (end_dt.hour == settings.operating_end_hour and end_dt.minute > 0)
    )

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

    res = {
        "dock_id": dock_id,
        "dock_type": expected_dock_type,
        "slot_start": start_dt.isoformat(timespec="seconds"),
        "slot_end": end_dt.isoformat(timespec="seconds"),
    }
    if outside_hours:
        res["operating_hours_warning"] = (
            f"Slot is outside warehouse operating hours ({settings.operating_start_hour:02d}:00-{settings.operating_end_hour:02d}:00)."
        )
    return res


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
