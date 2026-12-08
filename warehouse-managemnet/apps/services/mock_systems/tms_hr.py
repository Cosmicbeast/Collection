"""Mock TMS & HR queries and actions (Activities 01, 09, 11, 24, 25, 27)."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from apps.services.mock_systems.common import (
    assert_no_duplicate_dock_booking,
    assert_staff_not_overloaded,
    book_dock_appointment,
    insert_task,
    resolve_staff_member,
    validate_dock_slot,
)


def query_inbound_deliveries_due_today(
    conn: sqlite3.Connection,
    target_date: date,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Retrieve inbound deliveries due or overdue on target_date (Activity 01)."""
    date_str = target_date.isoformat()
    rows = conn.execute(
        """
        SELECT
            d.delivery_id,
            d.po_id,
            po.sku_id,
            s.name AS sku_name,
            po.ordered_qty,
            s.unit,
            d.carrier,
            d.expected_at,
            d.actual_at,
            d.status,
            da.dock_id,
            da.slot_start,
            da.slot_end
        FROM deliveries d
        JOIN purchase_orders po ON po.po_id = d.po_id
        JOIN skus s ON s.sku_id = po.sku_id
        LEFT JOIN dock_appointments da
            ON da.ref_type = 'INBOUND_DELIVERY' AND da.ref_id = d.delivery_id AND da.status = 'SCHEDULED'
        WHERE (
            substr(d.expected_at, 1, 10) = ?
            OR (substr(d.expected_at, 1, 10) < ? AND d.status != 'COMPLETED')
            OR d.status = 'OVERDUE'
        )
        ORDER BY
            CASE WHEN d.status = 'OVERDUE' THEN 0 ELSE 1 END,
            d.expected_at ASC;
        """,
        (date_str, date_str),
    ).fetchall()

    deliveries = [dict(r) for r in rows]
    overdue_count = sum(1 for d in deliveries if d["status"] == "OVERDUE")
    due_today_count = sum(1 for d in deliveries if d["status"] != "COMPLETED")

    return {
        "warehouse_id": warehouse_id,
        "reference_date": date_str,
        "total_matching_deliveries": len(deliveries),
        "open_or_overdue_count": due_today_count,
        "overdue_count": overdue_count,
        "deliveries": deliveries,
    }


def query_shift_workload_balance(
    conn: sqlite3.Connection,
    target_date: date,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Compare shift workload against available staff capacity on target_date (Activity 09)."""
    date_str = target_date.isoformat()
    shift_rows = conn.execute(
        """
        SELECT
            sh.shift_id,
            sh.shift_name,
            sh.shift_date,
            sh.capacity_hours,
            sh.assigned_hours,
            sh.status AS shift_status,
            st.staff_id,
            st.name AS staff_name,
            st.role
        FROM shifts sh
        JOIN staff st ON st.staff_id = sh.staff_id
        WHERE sh.shift_date = ? AND st.active = 1
        ORDER BY
            CASE sh.shift_name
                WHEN 'MORNING' THEN 1
                WHEN 'AFTERNOON' THEN 2
                ELSE 3
            END,
            st.staff_id;
        """,
        (date_str,),
    ).fetchall()

    grouped: dict[str, dict[str, Any]] = {}
    for r in shift_rows:
        sname = r["shift_name"]
        if sname not in grouped:
            grouped[sname] = {
                "shift_name": sname,
                "shift_date": r["shift_date"],
                "staff_count": 0,
                "total_capacity_hours": 0.0,
                "total_assigned_hours": 0.0,
                "staff_details": [],
            }
        bucket = grouped[sname]
        bucket["staff_count"] += 1
        bucket["total_capacity_hours"] = round(bucket["total_capacity_hours"] + float(r["capacity_hours"]), 2)
        bucket["total_assigned_hours"] = round(bucket["total_assigned_hours"] + float(r["assigned_hours"]), 2)
        bucket["staff_details"].append(
            {
                "shift_id": r["shift_id"],
                "staff_id": r["staff_id"],
                "staff_name": r["staff_name"],
                "role": r["role"],
                "capacity_hours": float(r["capacity_hours"]),
                "assigned_hours": float(r["assigned_hours"]),
                "status": r["shift_status"],
            }
        )

    shifts_summary = []
    flagged_shifts = []
    for bucket in grouped.values():
        cap = bucket["total_capacity_hours"]
        assigned = bucket["total_assigned_hours"]
        util_pct = round((assigned / cap) * 100.0, 2) if cap > 0 else 0.0
        statuses = {m["status"] for m in bucket["staff_details"]}
        if "UNDERSTAFFED" in statuses:
            balance_status = "UNDERSTAFFED_AND_OVERLOADED" if assigned > cap else "UNDERSTAFFED"
        elif assigned > cap or "OVERLOADED" in statuses:
            balance_status = "OVERLOADED"
        else:
            balance_status = "BALANCED"

        bucket["utilization_pct"] = util_pct
        bucket["workload_variance_hours"] = round(assigned - cap, 2)
        bucket["balance_status"] = balance_status
        shifts_summary.append(bucket)
        if balance_status != "BALANCED":
            flagged_shifts.append(bucket["shift_name"])

    open_tasks = conn.execute("SELECT COUNT(*) FROM tasks WHERE status IN ('OPEN', 'IN_PROGRESS', 'ESCALATED');").fetchone()[0]
    pending_orders = conn.execute(
        "SELECT COUNT(*) FROM outbound_orders WHERE status IN ('PENDING', 'PICKING', 'PICKED', 'PACKED');"
    ).fetchone()[0]

    return {
        "warehouse_id": warehouse_id,
        "reference_date": date_str,
        "shifts_count": len(shifts_summary),
        "flagged_shifts": flagged_shifts,
        "open_tasks_count": int(open_tasks),
        "active_outbound_orders_count": int(pending_orders),
        "shifts": shifts_summary,
    }


def validate_inbound_dock_appointment(
    conn: sqlite3.Connection,
    delivery_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 11 (inbound dock appointment) without mutating data."""
    deliv = conn.execute(
        """
        SELECT d.delivery_id, d.status, d.carrier, po.sku_id, s.name AS sku_name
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

    assert_no_duplicate_dock_booking(conn, ref_type="INBOUND_DELIVERY", ref_id=delivery_id)
    slot = validate_dock_slot(
        conn,
        dock_id=dock_id,
        expected_dock_type="INBOUND",
        slot_start=slot_start,
        slot_end=slot_end,
        managed_warehouse_id=managed_warehouse_id,
    )
    return {
        "delivery_id": delivery_id,
        "sku_id": deliv["sku_id"],
        "sku_name": deliv["sku_name"],
        "carrier": deliv["carrier"],
        **slot,
    }


def schedule_inbound_dock_appointment(
    conn: sqlite3.Connection,
    delivery_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 11 inbound dock appointment in SQLite."""
    validated = validate_inbound_dock_appointment(
        conn,
        delivery_id=delivery_id,
        dock_id=dock_id,
        slot_start=slot_start,
        slot_end=slot_end,
        managed_warehouse_id=managed_warehouse_id,
    )
    return book_dock_appointment(
        conn,
        dock_id=validated["dock_id"],
        ref_type="INBOUND_DELIVERY",
        ref_id=validated["delivery_id"],
        slot_start=validated["slot_start"],
        slot_end=validated["slot_end"],
    )


def validate_dispatch_dock_and_loading(
    conn: sqlite3.Connection,
    order_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    owner: str,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 24 (dispatch dock slot + vehicle loading task)."""
    order = conn.execute(
        """
        SELECT oo.order_id, oo.sku_id, oo.ordered_qty, oo.status, s.name AS sku_name, s.unit
        FROM outbound_orders oo
        JOIN skus s ON s.sku_id = oo.sku_id
        WHERE oo.order_id = ?;
        """,
        (order_id,),
    ).fetchone()
    if not order:
        raise ValueError(f"Unknown outbound order '{order_id}'.")
    if order["status"] in ("SHIPPED", "CANCELLED"):
        raise ValueError(f"Outbound order '{order_id}' is already {order['status']}.")

    assert_no_duplicate_dock_booking(conn, ref_type="OUTBOUND_SHIPMENT", ref_id=order_id)
    slot = validate_dock_slot(
        conn,
        dock_id=dock_id,
        expected_dock_type="OUTBOUND",
        slot_start=slot_start,
        slot_end=slot_end,
        managed_warehouse_id=managed_warehouse_id,
    )
    staff_member = resolve_staff_member(conn, owner, require_available=True)
    return {
        "order_id": order_id,
        "sku_id": order["sku_id"],
        "sku_name": order["sku_name"],
        "qty": int(order["ordered_qty"]),
        "unit": order["unit"],
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "notes": notes,
        **slot,
    }


def schedule_dispatch_dock_and_loading(
    conn: sqlite3.Connection,
    order_id: str,
    dock_id: str,
    slot_start: str,
    slot_end: str,
    owner: str,
    notes: str = "",
    due_date: str | None = None,
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 24 dispatch dock appointment and vehicle loading task."""
    v = validate_dispatch_dock_and_loading(
        conn,
        order_id=order_id,
        dock_id=dock_id,
        slot_start=slot_start,
        slot_end=slot_end,
        owner=owner,
        notes=notes,
        managed_warehouse_id=managed_warehouse_id,
    )
    appt = book_dock_appointment(
        conn,
        dock_id=v["dock_id"],
        ref_type="OUTBOUND_SHIPMENT",
        ref_id=v["order_id"],
        slot_start=v["slot_start"],
        slot_end=v["slot_end"],
    )
    desc = f"Load {v['order_id']} at {v['dock_id']} ({v['slot_start']} to {v['slot_end']})"
    task = insert_task(
        conn,
        task_type="VEHICLE_LOADING",
        ref_id=appt["reference_id"],
        sku_id=v["sku_id"],
        qty=v["qty"],
        description=desc,
        due_date=due_date or v["slot_start"][:10],
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="HIGH",
        notes=v["notes"] or desc,
    )
    return {
        "reference_id": appt["reference_id"],
        "task_id": task["reference_id"],
        "dock_id": v["dock_id"],
        "order_id": v["order_id"],
        "slot_start": v["slot_start"],
        "slot_end": v["slot_end"],
        "owner_staff_id": v["owner_staff_id"],
        "status": "SCHEDULED",
    }


def validate_shift_coverage_or_reassign(
    conn: sqlite3.Connection,
    owner: str,
    task_id: str | None = None,
    shift_id: str | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Validate Activity 27 (shift coverage request or task reassignment)."""
    if not task_id and not shift_id:
        raise ValueError("Provide at least task_id or shift_id to reassign or cover.")
    staff_member = resolve_staff_member(conn, owner, require_available=True)

    task_row = None
    if task_id:
        task_row = conn.execute("SELECT task_id, task_type, status, owner_staff_id FROM tasks WHERE task_id = ?;", (task_id,)).fetchone()
        if not task_row:
            raise ValueError(f"Unknown task '{task_id}'.")
        if task_row["status"] == "CLOSED":
            raise ValueError(f"Task '{task_id}' is already CLOSED.")

    shift_row = None
    if shift_id:
        sq = shift_id.strip().upper()
        shift_row = conn.execute(
            "SELECT shift_id, shift_name, shift_date, status FROM shifts WHERE UPPER(shift_id) = ?;",
            (sq,),
        ).fetchone()
        if not shift_row:
            shift_row = conn.execute(
                """
                SELECT shift_id, shift_name, shift_date, status
                FROM shifts
                WHERE UPPER(shift_name) = ?
                ORDER BY shift_date DESC,
                    CASE WHEN status IN ('UNDERSTAFFED', 'OVERLOADED') THEN 0 ELSE 1 END,
                    shift_id ASC
                LIMIT 1;
                """,
                (sq,),
            ).fetchone()
        if not shift_row:
            raise ValueError(f"Unknown shift '{shift_id}'.")

    ref_date = shift_row["shift_date"] if shift_row else None
    assert_staff_not_overloaded(conn, staff_member["staff_id"], reference_date=ref_date)

    return {
        "task_id": task_id,
        "shift_id": shift_row["shift_id"] if shift_row else None,
        "shift_name": shift_row["shift_name"] if shift_row else None,
        "shift_date": shift_row["shift_date"] if shift_row else None,
        "owner_staff_id": staff_member["staff_id"],
        "owner_name": staff_member["name"],
        "availability": staff_member["availability"],
        "notes": notes.strip(),
    }


def reassign_or_cover_shift(
    conn: sqlite3.Connection,
    owner: str,
    task_id: str | None = None,
    shift_id: str | None = None,
    notes: str = "",
    due_date: str | None = None,
) -> dict[str, Any]:
    """Persist Activity 27 shift coverage or task reassignment."""
    v = validate_shift_coverage_or_reassign(conn, owner=owner, task_id=task_id, shift_id=shift_id, notes=notes)
    if v["task_id"]:
        conn.execute(
            """
            UPDATE tasks
            SET owner_staff_id = ?,
                notes = CASE WHEN ? != '' THEN ? ELSE notes END,
                due_date = COALESCE(?, due_date),
                updated_at = datetime('now', 'localtime')
            WHERE task_id = ?;
            """,
            (v["owner_staff_id"], v["notes"], v["notes"], due_date, v["task_id"]),
        )
        return {
            "reference_id": v["task_id"],
            "action": "TASK_REASSIGNED",
            "owner_staff_id": v["owner_staff_id"],
            "owner_name": v["owner_name"],
            "status": "REASSIGNED",
        }

    conn.execute("UPDATE shifts SET status = 'COVERAGE_ASSIGNED' WHERE shift_id = ?;", (v["shift_id"],))
    desc = f"Provide coverage for {v['shift_name']} shift ({v['shift_id']})"
    task = insert_task(
        conn,
        task_type="SHIFT_COVERAGE",
        ref_id=v["shift_id"],
        description=desc,
        due_date=due_date or v["shift_date"],
        owner_staff_id=v["owner_staff_id"],
        owner_name=v["owner_name"],
        priority="HIGH",
        notes=v["notes"] or desc,
    )
    return {
        "reference_id": task["reference_id"],
        "shift_id": v["shift_id"],
        "action": "SHIFT_COVERAGE_ASSIGNED",
        "owner_staff_id": v["owner_staff_id"],
        "owner_name": v["owner_name"],
        "status": "OPEN",
    }
