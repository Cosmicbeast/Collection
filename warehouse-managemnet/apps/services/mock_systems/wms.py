"""Mock WMS operations backed by SQLite (Slice 1: Activity 04 & Activity 16)."""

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


def query_low_or_oos_skus(
    conn: sqlite3.Connection,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Deterministically compute OOS/below-minimum SKUs and low picking bins in WH-01."""
    sku_rows = conn.execute(
        """
        SELECT
            s.sku_id,
            s.name,
            s.min_stock_level,
            s.unit,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                              THEN ib.on_hand_qty - ib.reserved_qty ELSE 0 END), 0) AS available_qty,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                              THEN ib.on_hand_qty ELSE 0 END), 0) AS on_hand_qty,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                              THEN ib.reserved_qty ELSE 0 END), 0) AS reserved_qty
        FROM skus s
        LEFT JOIN inventory_batches ib ON ib.sku_id = s.sku_id
        LEFT JOIN bins b ON b.bin_id = ib.bin_id
        GROUP BY s.sku_id, s.name, s.min_stock_level, s.unit
        ORDER BY available_qty ASC, s.sku_id ASC;
        """,
        (managed_warehouse_id, managed_warehouse_id, managed_warehouse_id),
    ).fetchall()

    low_or_oos_skus = []
    for r in sku_rows:
        avail = int(r["available_qty"])
        min_lvl = int(r["min_stock_level"])
        if avail <= 0 or avail < min_lvl:
            low_or_oos_skus.append(
                {
                    "sku_id": r["sku_id"],
                    "name": r["name"],
                    "available_qty": avail,
                    "on_hand_qty": int(r["on_hand_qty"]),
                    "reserved_qty": int(r["reserved_qty"]),
                    "min_stock_level": min_lvl,
                    "shortfall": max(0, min_lvl - avail),
                    "unit": r["unit"],
                    "status": "OUT_OF_STOCK" if avail <= 0 else "BELOW_MINIMUM",
                }
            )

    picking_rows = conn.execute(
        """
        SELECT
            b.bin_id,
            b.zone,
            b.capacity_units,
            b.occupied_units,
            s.sku_id,
            s.name AS sku_name,
            s.min_stock_level,
            COALESCE(SUM(ib.on_hand_qty - ib.reserved_qty), 0) AS picking_available_qty
        FROM bins b
        JOIN inventory_batches ib ON ib.bin_id = b.bin_id AND ib.qc_status = 'PASSED'
        JOIN skus s ON s.sku_id = ib.sku_id
        WHERE b.warehouse_id = ? AND b.bin_type = 'PICKING'
        GROUP BY b.bin_id, b.zone, b.capacity_units, b.occupied_units, s.sku_id, s.name, s.min_stock_level
        HAVING picking_available_qty < s.min_stock_level
        ORDER BY picking_available_qty ASC;
        """,
        (managed_warehouse_id,),
    ).fetchall()

    low_picking_bins = []
    for pr in picking_rows:
        reserve_rows = conn.execute(
            """
            SELECT b.bin_id AS reserve_bin_id,
                   COALESCE(SUM(ib.on_hand_qty - ib.reserved_qty), 0) AS reserve_available_qty
            FROM inventory_batches ib
            JOIN bins b ON b.bin_id = ib.bin_id
            WHERE b.warehouse_id = ? AND b.bin_type = 'RESERVE'
              AND ib.sku_id = ? AND ib.qc_status = 'PASSED'
            GROUP BY b.bin_id
            HAVING reserve_available_qty > 0;
            """,
            (managed_warehouse_id, pr["sku_id"]),
        ).fetchall()
        low_picking_bins.append(
            {
                "bin_id": pr["bin_id"],
                "zone": pr["zone"],
                "sku_id": pr["sku_id"],
                "sku_name": pr["sku_name"],
                "picking_available_qty": int(pr["picking_available_qty"]),
                "min_stock_level": int(pr["min_stock_level"]),
                "free_bin_capacity": int(pr["capacity_units"]) - int(pr["occupied_units"]),
                "reserve_sources": [dict(rr) for rr in reserve_rows],
            }
        )

    return {
        "warehouse_id": managed_warehouse_id,
        "low_or_oos_count": len(low_or_oos_skus),
        "low_or_oos_skus": low_or_oos_skus,
        "low_picking_bins_count": len(low_picking_bins),
        "low_picking_bins": low_picking_bins,
    }


def validate_replenishment_request(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    owner: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate all constraints for a replenishment task without mutating data."""
    if qty <= 0:
        raise ValueError("Replenishment quantity must be greater than zero.")

    sku = conn.execute("SELECT sku_id, name, unit FROM skus WHERE sku_id = ?;", (sku_id,)).fetchone()
    if not sku:
        raise ValueError(f"Unknown SKU '{sku_id}'.")

    src_bin = conn.execute("SELECT * FROM bins WHERE bin_id = ?;", (source_bin_id,)).fetchone()
    if not src_bin:
        raise ValueError(f"Unknown source bin '{source_bin_id}'.")
    if src_bin["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Source bin '{source_bin_id}' is outside managed warehouse {managed_warehouse_id}.")
    if src_bin["bin_type"] != "RESERVE":
        raise ValueError(f"Source bin '{source_bin_id}' must be a RESERVE bin (got {src_bin['bin_type']}).")

    dst_bin = conn.execute("SELECT * FROM bins WHERE bin_id = ?;", (dest_bin_id,)).fetchone()
    if not dst_bin:
        raise ValueError(f"Unknown destination bin '{dest_bin_id}'.")
    if dst_bin["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Destination bin '{dest_bin_id}' is outside managed warehouse {managed_warehouse_id}.")
    if dst_bin["bin_type"] != "PICKING":
        raise ValueError(f"Destination bin '{dest_bin_id}' must be a PICKING bin (got {dst_bin['bin_type']}).")

    free_capacity = int(dst_bin["capacity_units"]) - int(dst_bin["occupied_units"])
    if qty > free_capacity:
        raise ValueError(
            f"Destination bin '{dest_bin_id}' only has {free_capacity} units of free capacity (requested {qty})."
        )

    avail_row = conn.execute(
        """
        SELECT COALESCE(SUM(on_hand_qty - reserved_qty), 0) AS avail
        FROM inventory_batches
        WHERE sku_id = ? AND bin_id = ? AND qc_status = 'PASSED';
        """,
        (sku_id, source_bin_id),
    ).fetchone()
    reserve_avail = int(avail_row["avail"])
    if qty > reserve_avail:
        raise ValueError(
            f"Insufficient unreserved stock for {sku_id} in {source_bin_id}: available {reserve_avail}, requested {qty}."
        )

    staff_member = resolve_staff_member(conn, owner)

    return {
        "sku_id": sku["sku_id"],
        "sku_name": sku["name"],
        "qty": qty,
        "unit": sku["unit"],
        "source_bin_id": source_bin_id,
        "dest_bin_id": dest_bin_id,
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "reserve_available_before": reserve_avail,
        "dest_free_capacity_before": free_capacity,
    }


def create_replenishment_task(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_bin_id: str,
    owner: str,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist a validated replenishment task into SQLite."""
    validated = validate_replenishment_request(
        conn,
        sku_id=sku_id,
        qty=qty,
        source_bin_id=source_bin_id,
        dest_bin_id=dest_bin_id,
        owner=owner,
        managed_warehouse_id=managed_warehouse_id,
    )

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
            "REPLENISHMENT",
            None,
            validated["sku_id"],
            validated["source_bin_id"],
            validated["dest_bin_id"],
            validated["qty"],
            validated["owner_staff_id"],
            "HIGH",
            "OPEN",
            notes or f"Replenish {validated['qty']} {validated['unit']} of {validated['sku_id']}",
            now_iso,
            now_iso,
        ),
    )

    return {
        "reference_id": task_id,
        "task_type": "REPLENISHMENT",
        "status": "OPEN",
        "sku_id": validated["sku_id"],
        "qty": validated["qty"],
        "source_bin_id": validated["source_bin_id"],
        "dest_bin_id": validated["dest_bin_id"],
        "owner_staff_id": validated["owner_staff_id"],
        "owner_name": validated["owner_name"],
        "created_at": now_iso,
    }
