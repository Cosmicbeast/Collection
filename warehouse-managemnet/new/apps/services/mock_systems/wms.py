"""Mock WMS operations backed by SQLite (Insights 04-08 & Actions 12-20, 21, 23, 26)."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from typing import Any
from uuid import uuid4

from apps.helpers.config import get_settings
from apps.services.mock_systems.common import (
    apply_batch_quarantine_or_disposal,
    apply_stock_count_adjustment,
    assert_bin_in_warehouse,
    assert_bin_single_sku,
    assert_sku_exists,
    assert_zone_not_blocked,
    get_sku_available_qty,
    insert_stock_request,
    insert_task,
    resolve_staff_member,
    set_bin_discrepancy_flag,
    suggest_putaway_bin,
    transfer_sku_stock,
)


def query_low_or_oos_skus(
    conn: sqlite3.Connection,
    managed_warehouse_id: str = "WH-01",
    target_date: date | None = None,
) -> dict[str, Any]:
    """Deterministically compute OOS/below-minimum SKUs (D2: excluding expired/held) and low picking bins."""
    today_str = (target_date or get_settings().effective_today).isoformat()
    sku_rows = conn.execute(
        """
        SELECT
            s.sku_id,
            s.name,
            s.min_stock_level,
            s.unit,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                               AND (ib.expiry_date IS NULL OR ib.expiry_date >= ?)
                              THEN ib.on_hand_qty - ib.reserved_qty ELSE 0 END), 0) AS available_qty,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                               AND (ib.expiry_date IS NULL OR ib.expiry_date >= ?)
                              THEN ib.on_hand_qty ELSE 0 END), 0) AS usable_qty,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                               AND ib.expiry_date IS NOT NULL AND ib.expiry_date < ?
                              THEN ib.on_hand_qty ELSE 0 END), 0) AS expired_qty,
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
        (managed_warehouse_id, today_str, managed_warehouse_id, today_str, managed_warehouse_id, today_str, managed_warehouse_id, managed_warehouse_id),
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
                    "usable_qty": int(r["usable_qty"]),
                    "expired_qty": int(r["expired_qty"]),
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
            COALESCE(SUM(CASE WHEN ib.expiry_date IS NULL OR ib.expiry_date >= ?
                              THEN ib.on_hand_qty - ib.reserved_qty ELSE 0 END), 0) AS picking_available_qty
        FROM bins b
        JOIN inventory_batches ib ON ib.bin_id = b.bin_id AND ib.qc_status = 'PASSED'
        JOIN skus s ON s.sku_id = ib.sku_id
        WHERE b.warehouse_id = ? AND b.bin_type = 'PICKING'
        GROUP BY b.bin_id, b.zone, b.capacity_units, b.occupied_units, s.sku_id, s.name, s.min_stock_level
        HAVING picking_available_qty < s.min_stock_level
        ORDER BY picking_available_qty ASC;
        """,
        (today_str, managed_warehouse_id),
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
    assert_zone_not_blocked(conn, src_bin["warehouse_id"], src_bin["zone"])
    if src_bin["bin_type"] != "RESERVE":
        raise ValueError(f"Source bin '{source_bin_id}' must be a RESERVE bin (got {src_bin['bin_type']}).")

    dst_bin = conn.execute("SELECT * FROM bins WHERE bin_id = ?;", (dest_bin_id,)).fetchone()
    if not dst_bin:
        raise ValueError(f"Unknown destination bin '{dest_bin_id}'.")
    if dst_bin["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Destination bin '{dest_bin_id}' is outside managed warehouse {managed_warehouse_id}.")
    assert_zone_not_blocked(conn, dst_bin["warehouse_id"], dst_bin["zone"])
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

    staff_member = resolve_staff_member(conn, owner, require_available=True, required_skill="REPLENISHMENT")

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
    due_date: str | None = None,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """D3 Opt B: Persist validated replenishment task; physical bin movement executes on ACT-29 CLOSED."""
    import json

    validated = validate_replenishment_request(
        conn,
        sku_id=sku_id,
        qty=qty,
        source_bin_id=source_bin_id,
        dest_bin_id=dest_bin_id,
        owner=owner,
        managed_warehouse_id=managed_warehouse_id,
    )
    movement_payload = json.dumps(
        {
            "movement": "TRANSFER",
            "sku_id": validated["sku_id"],
            "qty": validated["qty"],
            "source_bin_id": validated["source_bin_id"],
            "dest_bin_id": validated["dest_bin_id"],
            "allow_unbatched_source": False,
        }
    )
    desc = f"Replenish {validated['qty']} {validated['unit']} of {validated['sku_id']} ({validated['sku_name']}) from {validated['source_bin_id']} to {validated['dest_bin_id']}"
    return insert_task(
        conn,
        task_type="REPLENISHMENT",
        sku_id=validated["sku_id"],
        source_bin_id=validated["source_bin_id"],
        dest_bin_id=validated["dest_bin_id"],
        qty=validated["qty"],
        description=desc,
        due_date=due_date,
        owner_staff_id=validated["owner_staff_id"],
        owner_name=validated["owner_name"],
        priority="HIGH",
        notes=notes or desc,
        payload_json=movement_payload,
    )


def query_zone_capacity_utilization(
    conn: sqlite3.Connection,
    warehouse_id: str = "WH-01",
    threshold_pct: float | None = None,
) -> dict[str, Any]:
    """D8: Compute fill % & occupied/total bins for sellable zones (PICK/RESERVE) and separate non-sellable/blocked."""
    thresh = threshold_pct if threshold_pct is not None else get_settings().near_full_zone_pct
    rows = conn.execute(
        """
        SELECT
            z.zone_id AS zone,
            z.zone_name,
            z.zone_type,
            z.is_blocked,
            COUNT(b.bin_id) AS bin_count,
            COALESCE(SUM(CASE WHEN b.occupied_units > 0 THEN 1 ELSE 0 END), 0) AS occupied_bins,
            COALESCE(SUM(b.capacity_units), 0) AS total_capacity,
            COALESCE(SUM(b.occupied_units), 0) AS occupied_units
        FROM zones z
        LEFT JOIN bins b ON b.zone = z.zone_id AND b.warehouse_id = z.warehouse_id
        WHERE z.warehouse_id = ? AND z.zone_type NOT IN ('INBOUND_DOCK', 'OUTBOUND_DOCK')
        GROUP BY z.zone_id, z.zone_name, z.zone_type, z.is_blocked
        ORDER BY
            CASE WHEN z.zone_type IN ('PICK', 'RESERVE') THEN 0 ELSE 1 END,
            CASE WHEN COALESCE(SUM(b.capacity_units), 0) > 0
                 THEN CAST(SUM(b.occupied_units) AS REAL) / SUM(b.capacity_units) ELSE 0 END DESC,
            z.zone_id ASC;
        """,
        (warehouse_id,),
    ).fetchall()

    sellable_zones = []
    nearly_full = []
    non_sellable_areas = []
    blocked_zones = []
    for r in rows:
        cap = int(r["total_capacity"])
        occ = int(r["occupied_units"])
        util_pct = round((occ / cap) * 100.0, 2) if cap > 0 else 0.0
        is_full = util_pct >= thresh
        is_blocked = int(r["is_blocked"]) == 1
        entry = {
            "zone": r["zone"],
            "zone_name": r["zone_name"],
            "zone_type": r["zone_type"],
            "is_blocked": is_blocked,
            "bin_count": int(r["bin_count"]),
            "occupied_bins": int(r["occupied_bins"]),
            "total_capacity": cap,
            "occupied_units": occ,
            "free_units": cap - occ,
            "utilization_pct": util_pct,
            "status": "BLOCKED" if is_blocked else ("NEARLY_FULL" if is_full else "NORMAL"),
        }
        if is_blocked:
            blocked_zones.append(entry)
        if r["zone_type"] in {"PICK", "RESERVE"}:
            sellable_zones.append(entry)
            if is_full:
                nearly_full.append(entry)
        else:
            non_sellable_areas.append(entry)

    return {
        "warehouse_id": warehouse_id,
        "threshold_pct": thresh,
        "nearly_full_count": len(nearly_full),
        "nearly_full_zones": nearly_full,
        "zones": sellable_zones,
        "non_sellable_areas": non_sellable_areas,
        "blocked_zones_count": len(blocked_zones),
        "blocked_zones": blocked_zones,
    }


def query_ageing_and_expiring_stock(
    conn: sqlite3.Connection,
    target_date: date,
    warehouse_id: str = "WH-01",
    expiry_days: int | None = None,
    ageing_days: int | None = None,
    slow_lookback_days: int | None = None,
) -> dict[str, Any]:
    """D7: Identify >60d ageing, 14d slow-moving, <=30d near-expiry, and separate already-expired stock (Activity 06)."""
    settings = get_settings()
    exp_days = expiry_days if expiry_days is not None else settings.near_expiry_days
    age_thresh = ageing_days if ageing_days is not None else settings.ageing_days
    slow_days = slow_lookback_days if slow_lookback_days is not None else settings.slow_moving_days
    cutoff_pick_str = (target_date - timedelta(days=slow_days)).isoformat()
    rows = conn.execute(
        """
        SELECT
            ib.batch_id,
            ib.sku_id,
            s.name AS sku_name,
            s.unit,
            ib.bin_id,
            b.zone,
            ib.on_hand_qty,
            ib.received_date,
            ib.expiry_date,
            ib.qc_status,
            COALESCE(SUM(CASE WHEN substr(pl.picked_at, 1, 10) >= ? THEN pl.picked_qty ELSE 0 END), 0) AS recent_picked_qty
        FROM inventory_batches ib
        JOIN bins b ON b.bin_id = ib.bin_id
        JOIN skus s ON s.sku_id = ib.sku_id
        LEFT JOIN outbound_orders oo ON oo.sku_id = ib.sku_id
        LEFT JOIN pick_logs pl ON pl.order_id = oo.order_id
        WHERE b.warehouse_id = ? AND ib.on_hand_qty > 0 AND ib.qc_status != 'DISPOSED'
        GROUP BY
            ib.batch_id, ib.sku_id, s.name, s.unit, ib.bin_id, b.zone,
            ib.on_hand_qty, ib.received_date, ib.expiry_date, ib.qc_status
        ORDER BY ib.expiry_date IS NULL, ib.expiry_date ASC, ib.received_date ASC;
        """,
        (cutoff_pick_str, warehouse_id),
    ).fetchall()

    near_expiry = []
    already_expired = []
    ageing_or_slow = []
    for r in rows:
        rec_date = date.fromisoformat(r["received_date"])
        age_days = (target_date - rec_date).days
        recent_picks = int(r["recent_picked_qty"])
        exp_str = r["expiry_date"]
        days_to_exp = (date.fromisoformat(exp_str) - target_date).days if exp_str else None

        base = {
            "batch_id": r["batch_id"],
            "sku_id": r["sku_id"],
            "sku_name": r["sku_name"],
            "bin_id": r["bin_id"],
            "zone": r["zone"],
            "on_hand_qty": int(r["on_hand_qty"]),
            "unit": r["unit"],
            "received_date": r["received_date"],
            "age_days": age_days,
            "expiry_date": exp_str,
            "days_to_expiry": days_to_exp,
            "recent_picked_qty": recent_picks,
        }

        if days_to_exp is not None:
            if days_to_exp < 0:
                already_expired.append({**base, "flag": "EXPIRED"})
            elif days_to_exp <= exp_days:
                near_expiry.append({**base, "flag": "NEAR_EXPIRY"})

        if age_days > age_thresh or (age_days >= slow_days and recent_picks == 0):
            flags = []
            if age_days > age_thresh:
                flags.append("AGEING")
            if recent_picks == 0:
                flags.append("SLOW_MOVING")
            ageing_or_slow.append({**base, "flags": flags})

    return {
        "warehouse_id": warehouse_id,
        "reference_date": target_date.isoformat(),
        "expiry_threshold_days": exp_days,
        "ageing_threshold_days": age_thresh,
        "near_expiry_count": len(near_expiry),
        "near_expiry_batches": near_expiry,
        "already_expired_count": len(already_expired),
        "already_expired_batches": already_expired,
        "ageing_or_slow_count": len(ageing_or_slow),
        "ageing_or_slow_batches": ageing_or_slow,
    }


def query_stock_count_discrepancies(
    conn: sqlite3.Connection,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Retrieve SKUs with expected vs counted stock discrepancies (Activity 07)."""
    rows = conn.execute(
        """
        SELECT
            sc.count_id,
            sc.sku_id,
            s.name AS sku_name,
            s.unit,
            sc.bin_id,
            b.zone,
            sc.expected_qty,
            sc.counted_qty,
            (sc.counted_qty - sc.expected_qty) AS variance,
            sc.counted_at,
            sc.verified
        FROM stock_counts sc
        JOIN skus s ON s.sku_id = sc.sku_id
        JOIN bins b ON b.bin_id = sc.bin_id
        WHERE b.warehouse_id = ? AND sc.counted_qty != sc.expected_qty
        ORDER BY sc.counted_at DESC, ABS(sc.counted_qty - sc.expected_qty) DESC;
        """,
        (warehouse_id,),
    ).fetchall()

    recount_thresh = get_settings().discrepancy_recount_pct
    discrepancies = []
    for r in rows:
        exp = int(r["expected_qty"])
        cnt = int(r["counted_qty"])
        var = int(r["variance"])
        var_pct = round((abs(var) / exp) * 100.0, 2) if exp > 0 else 100.0
        recount_rec = var_pct >= recount_thresh
        discrepancies.append(
            {
                "count_id": r["count_id"],
                "sku_id": r["sku_id"],
                "sku_name": r["sku_name"],
                "unit": r["unit"],
                "bin_id": r["bin_id"],
                "zone": r["zone"],
                "expected_qty": exp,
                "counted_qty": cnt,
                "variance": var,
                "variance_pct": var_pct,
                "recount_recommended": recount_rec,
                "recommended_action": (
                    "Assign cycle count recount (ACT-17) before adjustment (>= 10% variance)"
                    if recount_rec
                    else "Raise stock adjustment request (ACT-18)"
                ),
                "counted_at": r["counted_at"],
                "verified": bool(r["verified"]),
            }
        )

    return {
        "warehouse_id": warehouse_id,
        "discrepancy_count": len(discrepancies),
        "discrepancies": discrepancies,
    }


def query_picking_efficiency(
    conn: sqlite3.Connection,
    target_date: date,
    lookback_days: int = 14,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Compute picking units per labour hour and pick accuracy over the lookback window (Activity 08)."""
    start_str = (target_date - timedelta(days=lookback_days)).isoformat()
    end_str = target_date.isoformat()

    rows = conn.execute(
        """
        SELECT
            pl.pick_id,
            pl.order_id,
            pl.staff_id,
            st.name AS staff_name,
            pl.picked_qty,
            pl.expected_qty,
            pl.labour_hours,
            pl.picked_at
        FROM pick_logs pl
        JOIN staff st ON st.staff_id = pl.staff_id
        WHERE substr(pl.picked_at, 1, 10) BETWEEN ? AND ?
        ORDER BY pl.picked_at DESC;
        """,
        (start_str, end_str),
    ).fetchall()

    total_picked = sum(int(r["picked_qty"]) for r in rows)
    total_expected = sum(int(r["expected_qty"]) for r in rows)
    total_abs_err = sum(abs(int(r["expected_qty"]) - int(r["picked_qty"])) for r in rows)
    total_hours = round(sum(float(r["labour_hours"]) for r in rows), 2)
    exact_picks = sum(1 for r in rows if int(r["picked_qty"]) == int(r["expected_qty"]))

    units_per_hour = round(total_picked / total_hours, 2) if total_hours > 0 else 0.0
    unit_accuracy_pct = round((1.0 - (total_abs_err / total_expected)) * 100.0, 2) if total_expected > 0 else 0.0
    exact_order_accuracy_pct = round((exact_picks / len(rows)) * 100.0, 2) if rows else 0.0

    by_staff: dict[str, dict[str, Any]] = {}
    for r in rows:
        sid = r["staff_id"]
        if sid not in by_staff:
            by_staff[sid] = {
                "staff_id": sid,
                "staff_name": r["staff_name"],
                "picks_count": 0,
                "picked_qty": 0,
                "expected_qty": 0,
                "labour_hours": 0.0,
            }
        entry = by_staff[sid]
        entry["picks_count"] += 1
        entry["picked_qty"] += int(r["picked_qty"])
        entry["expected_qty"] += int(r["expected_qty"])
        entry["labour_hours"] = round(entry["labour_hours"] + float(r["labour_hours"]), 2)

    operator_breakdown = []
    for entry in by_staff.values():
        hrs = entry["labour_hours"]
        entry["units_per_labour_hour"] = round(entry["picked_qty"] / hrs, 2) if hrs > 0 else 0.0
        operator_breakdown.append(entry)

    return {
        "warehouse_id": warehouse_id,
        "period_start": start_str,
        "period_end": end_str,
        "total_picks": len(rows),
        "total_picked_units": total_picked,
        "total_expected_units": total_expected,
        "total_labour_hours": total_hours,
        "units_per_labour_hour": units_per_hour,
        "pick_accuracy_pct": unit_accuracy_pct,
        "exact_order_accuracy_pct": exact_order_accuracy_pct,
        "operator_breakdown": operator_breakdown,
    }


# ---------------------------------------------------------------------------
# Activities 12-15, 17-20 (Inbound & Inventory Execution)
# ---------------------------------------------------------------------------


def validate_unloading_task(
    conn: sqlite3.Connection,
    delivery_id: str,
    owner: str,
    notes: str = "",
) -> dict[str, Any]:
    """Validate Activity 12 (unloading & goods-receipt task)."""
    deliv = conn.execute(
        """
        SELECT d.delivery_id, d.status, d.carrier, po.sku_id, s.name AS sku_name, po.ordered_qty, s.unit
        FROM deliveries d
        JOIN purchase_orders po ON po.po_id = d.po_id
        JOIN skus s ON s.sku_id = po.sku_id
        WHERE d.delivery_id = ?;
        """,
        (delivery_id,),
    ).fetchone()
    if not deliv:
        raise ValueError(f"Unknown delivery '{delivery_id}'.")
    if deliv["status"] == "COMPLETED":
        raise ValueError(f"Delivery '{delivery_id}' is already COMPLETED.")
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "delivery_id": delivery_id,
        "sku_id": deliv["sku_id"],
        "sku_name": deliv["sku_name"],
        "qty": int(deliv["ordered_qty"]),
        "unit": deliv["unit"],
        "carrier": deliv["carrier"],
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def assign_unloading_task(
    conn: sqlite3.Connection,
    delivery_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Persist Activity 12 unloading & goods-receipt task."""
    v = validate_unloading_task(conn, delivery_id=delivery_id, owner=owner, notes=notes)
    conn.execute("UPDATE deliveries SET status = 'UNLOADING' WHERE delivery_id = ? AND status IN ('SCHEDULED', 'ARRIVED', 'OVERDUE');", (delivery_id,))
    desc = f"Unload and receive {v['delivery_id']} ({v['sku_id']} - {v['sku_name']})"
    return insert_task(
        conn,
        task_type="UNLOAD_GR",
        ref_id=v["delivery_id"],
        sku_id=v["sku_id"],
        qty=v["qty"],
        description=desc,
        due_date=due_date,
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="HIGH",
        notes=v["notes"] or desc,
    )


def validate_gr_discrepancy(
    conn: sqlite3.Connection,
    delivery_id: str,
    sku_id: str,
    discrepancy_type: str,
    qty: int,
    notes: str = "",
) -> dict[str, Any]:
    """Validate Activity 13 (goods-receipt discrepancy)."""
    if qty <= 0:
        raise ValueError("Discrepancy quantity must be greater than zero.")
    dtype = discrepancy_type.strip().upper()
    if dtype not in {"MISSING", "EXCESS", "DAMAGED"}:
        raise ValueError("discrepancy_type must be one of MISSING, EXCESS, or DAMAGED.")
    deliv = conn.execute("SELECT delivery_id FROM deliveries WHERE delivery_id = ?;", (delivery_id,)).fetchone()
    if not deliv:
        raise ValueError(f"Unknown delivery '{delivery_id}'.")
    sku = assert_sku_exists(conn, sku_id)
    return {
        "delivery_id": delivery_id,
        "sku_id": sku["sku_id"],
        "sku_name": sku["name"],
        "discrepancy_type": dtype,
        "qty": qty,
        "unit": sku["unit"],
        "notes": notes,
    }


def record_gr_discrepancy(
    conn: sqlite3.Connection,
    delivery_id: str,
    sku_id: str,
    discrepancy_type: str,
    qty: int,
    notes: str = "",
) -> dict[str, Any]:
    """Persist Activity 13 goods-receipt discrepancy and flag receiving bin warning."""
    v = validate_gr_discrepancy(
        conn, delivery_id=delivery_id, sku_id=sku_id, discrepancy_type=discrepancy_type, qty=qty, notes=notes
    )
    disc_id = f"DSC-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO gr_discrepancies (discrepancy_id, delivery_id, sku_id, discrepancy_type, qty, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (disc_id, v["delivery_id"], v["sku_id"], v["discrepancy_type"], v["qty"], v["notes"], now_iso),
    )
    set_bin_discrepancy_flag(conn, "BIN-RCV-01", True)
    return {
        "reference_id": disc_id,
        "status": "RECORDED",
        "delivery_id": v["delivery_id"],
        "sku_id": v["sku_id"],
        "discrepancy_type": v["discrepancy_type"],
        "qty": v["qty"],
        "created_at": now_iso,
    }


def validate_qc_task(
    conn: sqlite3.Connection,
    batch_id: str,
    owner: str,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 14 (quality inspection task for a batch in WH-01)."""
    batch = conn.execute(
        """
        SELECT ib.batch_id, ib.sku_id, ib.bin_id, ib.on_hand_qty, ib.qc_status,
               b.warehouse_id, s.name AS sku_name, s.unit
        FROM inventory_batches ib
        JOIN bins b ON b.bin_id = ib.bin_id
        JOIN skus s ON s.sku_id = ib.sku_id
        WHERE ib.batch_id = ?;
        """,
        (batch_id,),
    ).fetchone()
    if not batch:
        raise ValueError(f"Unknown batch '{batch_id}'.")
    if batch["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Batch '{batch_id}' is outside managed warehouse {managed_warehouse_id}.")
    if batch["qc_status"] == "DISPOSED":
        raise ValueError(f"Batch '{batch_id}' is already DISPOSED.")
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "batch_id": batch_id,
        "sku_id": batch["sku_id"],
        "sku_name": batch["sku_name"],
        "bin_id": batch["bin_id"],
        "qty": int(batch["on_hand_qty"]),
        "unit": batch["unit"],
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def create_qc_task(
    conn: sqlite3.Connection,
    batch_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 14 quality inspection task."""
    v = validate_qc_task(conn, batch_id=batch_id, owner=owner, notes=notes, managed_warehouse_id=managed_warehouse_id)
    conn.execute("UPDATE inventory_batches SET qc_status = 'PENDING_QC' WHERE batch_id = ?;", (batch_id,))
    desc = f"Inspect batch {v['batch_id']} ({v['sku_id']} - {v['sku_name']})"
    return insert_task(
        conn,
        task_type="QUALITY_INSPECTION",
        ref_id=v["batch_id"],
        sku_id=v["sku_id"],
        source_bin_id=v["bin_id"],
        qty=v["qty"] if v["qty"] > 0 else None,
        description=desc,
        due_date=due_date,
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="HIGH",
        notes=v["notes"] or desc,
    )


def validate_putaway_task(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    dest_bin_id: str | None = None,
    owner: str = "",
    source_bin_id: str = "BIN-RCV-01",
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """D12 + D19: Validate Activity 15 putaway with 1-SKU-per-bin and hybrid auto-slotting."""
    if qty <= 0:
        raise ValueError("Putaway quantity must be greater than zero.")
    sku = assert_sku_exists(conn, sku_id)
    src = assert_bin_in_warehouse(conn, source_bin_id, managed_warehouse_id)
    if int(src["occupied_units"]) < qty:
        raise ValueError(f"Source bin '{source_bin_id}' only holds {src['occupied_units']} units (requested {qty}).")
    chosen_dest = dest_bin_id or suggest_putaway_bin(conn, sku_id=sku_id, qty=qty, warehouse_id=managed_warehouse_id)
    dst = assert_bin_in_warehouse(
        conn, chosen_dest, managed_warehouse_id, allowed_types={"PICKING", "RESERVE", "COLD"}, required_free_capacity=qty
    )
    assert_bin_single_sku(conn, dst["bin_id"], sku_id)
    staff_member = resolve_staff_member(conn, owner, require_available=True, required_skill="PUTAWAY")
    return {
        "sku_id": sku["sku_id"],
        "sku_name": sku["name"],
        "qty": qty,
        "unit": sku["unit"],
        "source_bin_id": source_bin_id,
        "dest_bin_id": dst["bin_id"],
        "dest_free_capacity_before": dst["free_capacity"],
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def assign_putaway_task(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    dest_bin_id: str | None = None,
    owner: str = "",
    source_bin_id: str = "BIN-RCV-01",
    notes: str = "",
    due_date: str | None = None,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """D3 Opt B: Persist Activity 15 putaway task; physical bin movement executes on ACT-29 CLOSED."""
    import json

    v = validate_putaway_task(
        conn,
        sku_id=sku_id,
        qty=qty,
        dest_bin_id=dest_bin_id,
        owner=owner,
        source_bin_id=source_bin_id,
        notes=notes,
        managed_warehouse_id=managed_warehouse_id,
    )
    movement_payload = json.dumps(
        {
            "movement": "TRANSFER",
            "sku_id": v["sku_id"],
            "qty": v["qty"],
            "source_bin_id": v["source_bin_id"],
            "dest_bin_id": v["dest_bin_id"],
            "allow_unbatched_source": True,
        }
    )
    desc = f"Putaway {v['qty']} {v['unit']} of {v['sku_id']} ({v['sku_name']}) from {v['source_bin_id']} to {v['dest_bin_id']}"
    return insert_task(
        conn,
        task_type="PUTAWAY",
        sku_id=v["sku_id"],
        source_bin_id=v["source_bin_id"],
        dest_bin_id=v["dest_bin_id"],
        qty=v["qty"],
        description=desc,
        due_date=due_date,
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="NORMAL",
        notes=v["notes"] or desc,
        payload_json=movement_payload,
    )


def validate_cycle_count_task(
    conn: sqlite3.Connection,
    owner: str,
    sku_id: str | None = None,
    bin_id: str | None = None,
    zone: str | None = None,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 17 (cycle-count task for a SKU, bin, or zone in WH-01)."""
    if not any([sku_id, bin_id, zone]):
        raise ValueError("Provide at least one target: sku_id, bin_id, or zone.")
    sku = assert_sku_exists(conn, sku_id) if sku_id else None
    if bin_id:
        assert_bin_in_warehouse(conn, bin_id, managed_warehouse_id)
    if zone:
        z_row = conn.execute(
            "SELECT 1 FROM bins WHERE warehouse_id = ? AND zone = ? LIMIT 1;",
            (managed_warehouse_id, zone),
        ).fetchone()
        if not z_row:
            raise ValueError(f"Unknown zone '{zone}' in {managed_warehouse_id}.")
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "sku_id": sku["sku_id"] if sku else None,
        "sku_name": sku["name"] if sku else None,
        "bin_id": bin_id,
        "zone": zone,
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def assign_cycle_count_task(
    conn: sqlite3.Connection,
    owner: str,
    sku_id: str | None = None,
    bin_id: str | None = None,
    zone: str | None = None,
    notes: str = "",
    due_date: str | None = None,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 17 cycle-count task and mark targeted bin for floor inspection."""
    v = validate_cycle_count_task(
        conn, owner=owner, sku_id=sku_id, bin_id=bin_id, zone=zone, notes=notes, managed_warehouse_id=managed_warehouse_id
    )
    if v["bin_id"]:
        set_bin_discrepancy_flag(conn, v["bin_id"], True)
    target_desc = ", ".join(p for p in [v["sku_id"], v["bin_id"], v["zone"]] if p)
    desc = f"Cycle count for {target_desc}"
    return insert_task(
        conn,
        task_type="CYCLE_COUNT",
        ref_id=v["zone"],
        sku_id=v["sku_id"],
        source_bin_id=v["bin_id"],
        description=desc,
        due_date=due_date,
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="HIGH",
        notes=v["notes"] or desc,
    )


def validate_stock_adjustment_request(
    conn: sqlite3.Connection,
    count_id: str,
    reason: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 18 (stock adjustment request for a verified discrepancy)."""
    if not reason.strip():
        raise ValueError("Reason is required for a stock adjustment request.")
    cnt = conn.execute(
        """
        SELECT sc.*, b.warehouse_id, s.name AS sku_name, s.unit
        FROM stock_counts sc
        JOIN bins b ON b.bin_id = sc.bin_id
        JOIN skus s ON s.sku_id = sc.sku_id
        WHERE sc.count_id = ?;
        """,
        (count_id,),
    ).fetchone()
    if not cnt:
        raise ValueError(f"Unknown stock count '{count_id}'.")
    if cnt["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Stock count '{count_id}' is outside managed warehouse {managed_warehouse_id}.")
    if not cnt["verified"]:
        raise ValueError(f"Stock count '{count_id}' is not verified yet; verify count before raising an adjustment.")
    delta = int(cnt["counted_qty"]) - int(cnt["expected_qty"])
    if delta == 0:
        raise ValueError(f"Stock count '{count_id}' has zero discrepancy.")
    exp = int(cnt["expected_qty"])
    var_pct = round((abs(delta) / exp) * 100.0, 2) if exp > 0 else 100.0
    recount_rec = var_pct >= get_settings().discrepancy_recount_pct
    return {
        "count_id": count_id,
        "sku_id": cnt["sku_id"],
        "sku_name": cnt["sku_name"],
        "bin_id": cnt["bin_id"],
        "expected_qty": exp,
        "counted_qty": int(cnt["counted_qty"]),
        "adjustment_qty": abs(delta),
        "variance": delta,
        "variance_pct": var_pct,
        "recount_recommended": recount_rec,
        "unit": cnt["unit"],
        "reason": reason.strip(),
    }


def raise_stock_adjustment_request(
    conn: sqlite3.Connection,
    count_id: str,
    reason: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 18 stock adjustment, mutate batch/bin stock, and clear bin discrepancy flag."""
    v = validate_stock_adjustment_request(
        conn, count_id=count_id, reason=reason, managed_warehouse_id=managed_warehouse_id
    )
    apply_stock_count_adjustment(
        conn,
        count_id=v["count_id"],
        sku_id=v["sku_id"],
        bin_id=v["bin_id"],
        delta=v["variance"],
    )
    return insert_stock_request(
        conn,
        request_type="ADJUSTMENT",
        sku_id=v["sku_id"],
        source_bin_id=v["bin_id"],
        qty=v["adjustment_qty"],
        reason=f"[{v['count_id']} variance {v['variance']:+d}] {v['reason']}",
    )


def validate_quarantine_or_disposal(
    conn: sqlite3.Connection,
    batch_id: str,
    action_type: str,
    qty: int,
    reason: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 19 (quarantine or disposal request for damaged/expired stock)."""
    if qty <= 0:
        raise ValueError("Quantity must be greater than zero.")
    if not reason.strip():
        raise ValueError("Reason is required for quarantine/disposal.")
    atype = action_type.strip().upper()
    if atype not in {"QUARANTINE", "DISPOSAL"}:
        raise ValueError("action_type must be QUARANTINE or DISPOSAL.")
    batch = conn.execute(
        """
        SELECT ib.*, b.warehouse_id, s.name AS sku_name, s.unit
        FROM inventory_batches ib
        JOIN bins b ON b.bin_id = ib.bin_id
        JOIN skus s ON s.sku_id = ib.sku_id
        WHERE ib.batch_id = ?;
        """,
        (batch_id,),
    ).fetchone()
    if not batch:
        raise ValueError(f"Unknown batch '{batch_id}'.")
    if batch["warehouse_id"] != managed_warehouse_id:
        raise ValueError(f"Batch '{batch_id}' is outside managed warehouse {managed_warehouse_id}.")
    unreserved = int(batch["on_hand_qty"]) - int(batch["reserved_qty"])
    if qty > unreserved:
        raise ValueError(
            f"Requested qty {qty} exceeds unreserved available stock {unreserved} "
            f"(on_hand {batch['on_hand_qty']}, reserved {batch['reserved_qty']}) for batch '{batch_id}'."
        )
    if atype == "QUARANTINE":
        assert_bin_in_warehouse(conn, "BIN-QRN-01", managed_warehouse_id, required_free_capacity=qty)
    return {
        "batch_id": batch_id,
        "sku_id": batch["sku_id"],
        "sku_name": batch["sku_name"],
        "bin_id": batch["bin_id"],
        "action_type": atype,
        "qty": qty,
        "unit": batch["unit"],
        "reason": reason.strip(),
    }


def request_quarantine_or_disposal(
    conn: sqlite3.Connection,
    batch_id: str,
    action_type: str,
    qty: int,
    reason: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 19 quarantine or disposal and update batch/bin quantities & quarantine flag."""
    v = validate_quarantine_or_disposal(
        conn, batch_id=batch_id, action_type=action_type, qty=qty, reason=reason, managed_warehouse_id=managed_warehouse_id
    )
    apply_batch_quarantine_or_disposal(
        conn,
        batch_id=v["batch_id"],
        action_type=v["action_type"],
        qty=v["qty"],
    )
    return insert_stock_request(
        conn,
        request_type=v["action_type"],
        sku_id=v["sku_id"],
        batch_id=v["batch_id"],
        source_bin_id=v["bin_id"],
        qty=v["qty"],
        reason=v["reason"],
    )


def validate_stock_transfer_request(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_warehouse_id: str,
    dest_bin_id: str,
    source_warehouse_id: str = "WH-01",
    reason: str = "Stock balancing",
    managed_warehouse_id: str = "WH-01",
    transfer_warehouse_id: str = "WH-02",
) -> dict[str, Any]:
    """D6 + D12: Validate Activity 20 bidirectional transfer (WH-01<->WH-01, WH-01->WH-02, WH-02->WH-01)."""
    if qty <= 0:
        raise ValueError("Transfer quantity must be greater than zero.")
    if source_bin_id == dest_bin_id:
        raise ValueError("Source and destination bins must be different.")
    allowed_wh = {managed_warehouse_id, transfer_warehouse_id}
    if source_warehouse_id not in allowed_wh or dest_warehouse_id not in allowed_wh:
        raise ValueError(f"Unsupported warehouse pair ({source_warehouse_id} -> {dest_warehouse_id}).")
    if source_warehouse_id != managed_warehouse_id and dest_warehouse_id != managed_warehouse_id:
        raise ValueError(f"Transfer must have at least one end in {managed_warehouse_id}.")
    sku = assert_sku_exists(conn, sku_id)
    assert_bin_in_warehouse(conn, source_bin_id, source_warehouse_id)
    avail = get_sku_available_qty(conn, sku_id=sku_id, warehouse_id=source_warehouse_id, bin_id=source_bin_id)
    if qty > avail:
        raise ValueError(f"Insufficient unreserved stock for {sku_id} in {source_bin_id}: {avail} available vs {qty}.")
    dst = assert_bin_in_warehouse(conn, dest_bin_id, dest_warehouse_id, required_free_capacity=qty)
    if dest_warehouse_id == managed_warehouse_id:
        assert_bin_single_sku(conn, dst["bin_id"], sku_id)
    return {
        "sku_id": sku["sku_id"],
        "sku_name": sku["name"],
        "qty": qty,
        "unit": sku["unit"],
        "source_warehouse_id": source_warehouse_id,
        "source_bin_id": source_bin_id,
        "dest_warehouse_id": dest_warehouse_id,
        "dest_bin_id": dst["bin_id"],
        "reason": reason.strip() or "Stock balancing",
    }


def create_stock_transfer_request(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    source_bin_id: str,
    dest_warehouse_id: str,
    dest_bin_id: str,
    source_warehouse_id: str = "WH-01",
    reason: str = "Stock balancing",
    managed_warehouse_id: str = "WH-01",
    transfer_warehouse_id: str = "WH-02",
) -> dict[str, Any]:
    """D6: Persist Activity 20 stock transfer request (never modifies WH-02 internal records)."""
    v = validate_stock_transfer_request(
        conn,
        sku_id=sku_id,
        qty=qty,
        source_bin_id=source_bin_id,
        dest_warehouse_id=dest_warehouse_id,
        dest_bin_id=dest_bin_id,
        source_warehouse_id=source_warehouse_id,
        reason=reason,
        managed_warehouse_id=managed_warehouse_id,
        transfer_warehouse_id=transfer_warehouse_id,
    )
    if v["source_warehouse_id"] == managed_warehouse_id and v["dest_warehouse_id"] == managed_warehouse_id:
        transfer_sku_stock(
            conn,
            sku_id=v["sku_id"],
            qty=v["qty"],
            source_bin_id=v["source_bin_id"],
            dest_bin_id=v["dest_bin_id"],
        )
    return insert_stock_request(
        conn,
        request_type="TRANSFER",
        sku_id=v["sku_id"],
        source_bin_id=v["source_bin_id"],
        dest_warehouse_id=v["dest_warehouse_id"],
        dest_bin_id=v["dest_bin_id"],
        qty=v["qty"],
        reason=v["reason"],
    )
