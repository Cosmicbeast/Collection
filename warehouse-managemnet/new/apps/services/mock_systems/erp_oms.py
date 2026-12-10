"""Mock ERP & OMS queries and actions (Activities 02, 03, 21, 22, 23, 25, 26)."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from typing import Any
from uuid import uuid4

from apps.helpers.config import get_settings
from apps.services.mock_systems.common import (
    assert_sku_exists,
    consume_outbound_sku_stock,
    get_sku_available_qty,
    insert_task,
    reserve_sku_stock,
    resolve_staff_member,
)


def query_yesterday_volume_variance(
    conn: sqlite3.Connection,
    target_date: date,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Compare yesterday's actual receiving & dispatch volumes against planned targets (Activity 02)."""
    yesterday_str = (target_date - timedelta(days=1)).isoformat()

    target_row = conn.execute(
        """
        SELECT target_date, planned_receiving_units, planned_dispatch_units
        FROM daily_volume_targets
        WHERE target_date = ?;
        """,
        (yesterday_str,),
    ).fetchone()

    planned_rcv = int(target_row["planned_receiving_units"]) if target_row else 0
    planned_dsp = int(target_row["planned_dispatch_units"]) if target_row else 0

    rcv_row = conn.execute(
        """
        SELECT COALESCE(SUM(po.ordered_qty), 0) AS actual_receiving
        FROM deliveries d
        JOIN purchase_orders po ON po.po_id = d.po_id
        WHERE d.status = 'COMPLETED'
          AND substr(COALESCE(d.actual_at, d.expected_at), 1, 10) = ?;
        """,
        (yesterday_str,),
    ).fetchone()
    actual_rcv = int(rcv_row["actual_receiving"])

    dsp_row = conn.execute(
        """
        SELECT COALESCE(SUM(oo.ordered_qty), 0) AS actual_dispatch
        FROM shipments sh
        JOIN outbound_orders oo ON oo.order_id = sh.order_id
        WHERE sh.status = 'HANDED_OVER'
          AND substr(sh.dispatched_at, 1, 10) = ?;
        """,
        (yesterday_str,),
    ).fetchone()
    actual_dsp = int(dsp_row["actual_dispatch"])

    rcv_var = actual_rcv - planned_rcv
    dsp_var = actual_dsp - planned_dsp
    rcv_var_pct = round((rcv_var / planned_rcv) * 100.0, 2) if planned_rcv > 0 else 0.0
    dsp_var_pct = round((dsp_var / planned_dsp) * 100.0, 2) if planned_dsp > 0 else 0.0

    return {
        "warehouse_id": warehouse_id,
        "date": yesterday_str,
        "has_plan_target": target_row is not None,
        "receiving": {
            "planned_units": planned_rcv,
            "actual_units": actual_rcv,
            "variance_units": rcv_var,
            "variance_pct": rcv_var_pct,
            "status": "BELOW_PLAN" if rcv_var < 0 else ("ABOVE_PLAN" if rcv_var > 0 else "ON_PLAN"),
        },
        "dispatch": {
            "planned_units": planned_dsp,
            "actual_units": actual_dsp,
            "variance_units": dsp_var,
            "variance_pct": dsp_var_pct,
            "status": "BELOW_PLAN" if dsp_var < 0 else ("ABOVE_PLAN" if dsp_var > 0 else "ON_PLAN"),
        },
    }


def query_at_risk_outbound_orders(
    conn: sqlite3.Connection,
    target_date: date,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Identify outbound orders at risk of missing dispatch deadlines and explain why (Activity 03)."""
    date_str = target_date.isoformat()
    settings = get_settings()
    ref_now = settings.effective_now
    rows = conn.execute(
        """
        SELECT
            oo.order_id,
            oo.sku_id,
            s.name AS sku_name,
            s.unit,
            oo.ordered_qty,
            oo.dispatch_deadline,
            oo.priority,
            oo.status,
            COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                               AND (ib.expiry_date IS NULL OR ib.expiry_date >= ?)
                              THEN ib.on_hand_qty - ib.reserved_qty ELSE 0 END), 0) AS available_qty
        FROM outbound_orders oo
        JOIN skus s ON s.sku_id = oo.sku_id
        LEFT JOIN inventory_batches ib ON ib.sku_id = oo.sku_id
        LEFT JOIN bins b ON b.bin_id = ib.bin_id
        WHERE oo.status NOT IN ('SHIPPED', 'CANCELLED')
          AND substr(oo.dispatch_deadline, 1, 10) <= ?
        GROUP BY oo.order_id, oo.sku_id, s.name, s.unit, oo.ordered_qty, oo.dispatch_deadline, oo.priority, oo.status
        ORDER BY oo.dispatch_deadline ASC;
        """,
        (warehouse_id, date_str, date_str),
    ).fetchall()

    at_risk_orders = []
    for r in rows:
        reasons: list[str] = []
        avail = int(r["available_qty"])
        ordered = int(r["ordered_qty"])
        if avail < ordered:
            reasons.append(f"Insufficient available stock ({avail} available vs {ordered} ordered)")
        if r["status"] in ("PENDING", "PICKING"):
            reasons.append(f"Order is still {r['status']} on dispatch deadline day ({r['dispatch_deadline']})")
        try:
            dl = datetime.fromisoformat(r["dispatch_deadline"])
            if dl.tzinfo is None:
                dl = dl.replace(tzinfo=ref_now.tzinfo)
            hours_left = (dl - ref_now).total_seconds() / 3600.0
            if hours_left <= settings.order_risk_hours and r["status"] not in ("LOADED", "SHIPPED"):
                reasons.append(f"Within {settings.order_risk_hours}h dispatch cutoff window")
            if dl.hour < settings.operating_start_hour or dl.hour >= settings.operating_end_hour:
                reasons.append(
                    f"Deadline outside warehouse operating hours ({settings.operating_start_hour:02d}:00-{settings.operating_end_hour:02d}:00)"
                )
        except ValueError:
            pass

        dock_appt = conn.execute(
            """
            SELECT appointment_id FROM dock_appointments
            WHERE ref_type = 'OUTBOUND_SHIPMENT' AND ref_id = ? AND status = 'SCHEDULED';
            """,
            (r["order_id"],),
        ).fetchone()
        if not dock_appt:
            reasons.append("No outbound dispatch dock appointment scheduled")

        if reasons:
            at_risk_orders.append(
                {
                    "order_id": r["order_id"],
                    "sku_id": r["sku_id"],
                    "sku_name": r["sku_name"],
                    "ordered_qty": ordered,
                    "available_qty": avail,
                    "unit": r["unit"],
                    "dispatch_deadline": r["dispatch_deadline"],
                    "priority": r["priority"],
                    "status": r["status"],
                    "risk_reasons": reasons,
                }
            )

    return {
        "warehouse_id": warehouse_id,
        "reference_date": date_str,
        "at_risk_count": len(at_risk_orders),
        "at_risk_orders": at_risk_orders,
    }


def _fetch_active_order(conn: sqlite3.Connection, order_id: str) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT oo.*, s.name AS sku_name, s.unit
        FROM outbound_orders oo
        JOIN skus s ON s.sku_id = oo.sku_id
        WHERE oo.order_id = ?;
        """,
        (order_id,),
    ).fetchone()
    if not row:
        raise ValueError(f"Unknown outbound order '{order_id}'.")
    if row["status"] in ("SHIPPED", "CANCELLED"):
        raise ValueError(f"Outbound order '{order_id}' is already {row['status']}.")
    return row


def validate_picking_task(
    conn: sqlite3.Connection,
    order_id: str,
    owner: str,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 21 (outbound picking task)."""
    order = _fetch_active_order(conn, order_id)
    avail = get_sku_available_qty(conn, sku_id=order["sku_id"], warehouse_id=managed_warehouse_id)
    if avail < int(order["ordered_qty"]):
        raise ValueError(
            f"Insufficient available stock for {order['sku_id']} ({order['sku_name']}): "
            f"{avail} available vs {order['ordered_qty']} ordered."
        )
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "order_id": order_id,
        "sku_id": order["sku_id"],
        "sku_name": order["sku_name"],
        "qty": int(order["ordered_qty"]),
        "unit": order["unit"],
        "priority": order["priority"],
        "dispatch_deadline": order["dispatch_deadline"],
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def create_picking_task(
    conn: sqlite3.Connection,
    order_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 21 picking task, reserve batch stock, and mark order PICKING."""
    v = validate_picking_task(conn, order_id=order_id, owner=owner, notes=notes, managed_warehouse_id=managed_warehouse_id)
    source_bin_id = reserve_sku_stock(conn, sku_id=v["sku_id"], qty=v["qty"], warehouse_id=managed_warehouse_id)
    conn.execute("UPDATE outbound_orders SET status = 'PICKING' WHERE order_id = ? AND status = 'PENDING';", (order_id,))
    desc = f"Pick {v['qty']} {v['unit']} of {v['sku_id']} ({v['sku_name']}) for {v['order_id']}"
    return insert_task(
        conn,
        task_type="PICKING",
        ref_id=v["order_id"],
        sku_id=v["sku_id"],
        source_bin_id=source_bin_id,
        qty=v["qty"],
        description=desc,
        due_date=due_date or v["dispatch_deadline"][:10],
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority=v["priority"],
        notes=v["notes"] or desc,
    )


def validate_reprioritize_order(
    conn: sqlite3.Connection,
    order_id: str,
    priority: str,
    reason: str = "",
) -> dict[str, Any]:
    """Validate Activity 22 (reprioritize outbound order)."""
    prio = priority.strip().upper()
    if prio not in {"LOW", "NORMAL", "HIGH", "URGENT"}:
        raise ValueError("priority must be one of LOW, NORMAL, HIGH, or URGENT.")
    order = _fetch_active_order(conn, order_id)
    return {
        "order_id": order_id,
        "sku_id": order["sku_id"],
        "sku_name": order["sku_name"],
        "old_priority": order["priority"],
        "new_priority": prio,
        "status": order["status"],
        "reason": reason.strip(),
    }


def reprioritize_outbound_order(
    conn: sqlite3.Connection,
    order_id: str,
    priority: str,
    reason: str = "",
) -> dict[str, Any]:
    """Persist Activity 22 priority update."""
    v = validate_reprioritize_order(conn, order_id=order_id, priority=priority, reason=reason)
    conn.execute("UPDATE outbound_orders SET priority = ? WHERE order_id = ?;", (v["new_priority"], order_id))
    return {
        "reference_id": order_id,
        "status": "REPRIORITIZED",
        "order_status": v["status"],
        "old_priority": v["old_priority"],
        "priority": v["new_priority"],
        "sku_id": v["sku_id"],
        "reason": v["reason"],
    }


def validate_packing_task(
    conn: sqlite3.Connection,
    order_id: str,
    owner: str,
    notes: str = "",
) -> dict[str, Any]:
    """Validate Activity 23 (packing and shipment verification task)."""
    order = _fetch_active_order(conn, order_id)
    if order["status"] not in ("PICKING", "PICKED"):
        raise ValueError(f"Order '{order_id}' must be PICKING or PICKED before packing (got {order['status']}).")
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "order_id": order_id,
        "sku_id": order["sku_id"],
        "sku_name": order["sku_name"],
        "qty": int(order["ordered_qty"]),
        "unit": order["unit"],
        "dispatch_deadline": order["dispatch_deadline"],
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def assign_packing_task(
    conn: sqlite3.Connection,
    order_id: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Persist Activity 23 packing & verification task."""
    v = validate_packing_task(conn, order_id=order_id, owner=owner, notes=notes)
    desc = f"Pack and verify shipment for {v['order_id']} ({v['sku_id']} - {v['sku_name']})"
    return insert_task(
        conn,
        task_type="PACKING_VERIFICATION",
        ref_id=v["order_id"],
        sku_id=v["sku_id"],
        qty=v["qty"],
        description=desc,
        due_date=due_date or v["dispatch_deadline"][:10],
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="HIGH",
        notes=v["notes"] or desc,
    )


def validate_shipment_handover(
    conn: sqlite3.Connection,
    order_id: str,
    carrier: str,
    handover_ref: str,
) -> dict[str, Any]:
    """Validate Activity 25 (shipment handover recording)."""
    if not carrier.strip():
        raise ValueError("Carrier name is required.")
    if not handover_ref.strip():
        raise ValueError("Handover reference number is required.")
    order = _fetch_active_order(conn, order_id)
    return {
        "order_id": order_id,
        "sku_id": order["sku_id"],
        "sku_name": order["sku_name"],
        "qty": int(order["ordered_qty"]),
        "carrier": carrier.strip(),
        "handover_ref": handover_ref.strip(),
    }


def record_shipment_handover(
    conn: sqlite3.Connection,
    order_id: str,
    carrier: str,
    handover_ref: str,
) -> dict[str, Any]:
    """Persist Activity 25 shipment handover and mark order SHIPPED."""
    v = validate_shipment_handover(conn, order_id=order_id, carrier=carrier, handover_ref=handover_ref)
    shipment_id = f"SHP-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO shipments (shipment_id, order_id, carrier, handover_ref, dispatched_at, status)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        (shipment_id, v["order_id"], v["carrier"], v["handover_ref"], now_iso, "HANDED_OVER"),
    )
    consume_outbound_sku_stock(conn, sku_id=v["sku_id"], qty=v["qty"])
    conn.execute("UPDATE outbound_orders SET status = 'SHIPPED' WHERE order_id = ?;", (v["order_id"],))
    return {
        "reference_id": shipment_id,
        "order_id": v["order_id"],
        "carrier": v["carrier"],
        "handover_ref": v["handover_ref"],
        "status": "HANDED_OVER",
        "dispatched_at": now_iso,
    }


def validate_return_inspection_task(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    return_ref: str,
    owner: str,
    notes: str = "",
) -> dict[str, Any]:
    """Validate Activity 26 (return inspection & restocking task)."""
    if qty <= 0:
        raise ValueError("Return quantity must be greater than zero.")
    if not return_ref.strip():
        raise ValueError("Return reference or order ID is required.")
    sku = assert_sku_exists(conn, sku_id)
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "sku_id": sku["sku_id"],
        "sku_name": sku["name"],
        "qty": qty,
        "unit": sku["unit"],
        "return_ref": return_ref.strip(),
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
    }


def create_return_inspection_task(
    conn: sqlite3.Connection,
    sku_id: str,
    qty: int,
    return_ref: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Persist Activity 26 return inspection and restocking task."""
    v = validate_return_inspection_task(
        conn, sku_id=sku_id, qty=qty, return_ref=return_ref, owner=owner, notes=notes
    )
    desc = f"Inspect and restock return {v['return_ref']} ({v['qty']} {v['unit']} of {v['sku_id']} - {v['sku_name']})"
    return insert_task(
        conn,
        task_type="RETURN_INSPECTION_RESTOCK",
        ref_id=v["return_ref"],
        sku_id=v["sku_id"],
        qty=v["qty"],
        description=desc,
        due_date=due_date,
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="NORMAL",
        notes=v["notes"] or desc,
    )
