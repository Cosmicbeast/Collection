"""Mock Service Desk & Daily Summary operations (Activities 10, 28, 29, 30)."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from typing import Any
from uuid import uuid4

from apps.helpers.config import get_settings
from apps.services.mock_systems.common import resolve_staff_member
from apps.services.mock_systems.erp_oms import (
    query_at_risk_outbound_orders,
    query_yesterday_volume_variance,
)
from apps.services.mock_systems.tms_hr import (
    query_inbound_deliveries_due_today,
    query_shift_workload_balance,
)
from apps.services.mock_systems.wms import (
    query_ageing_and_expiring_stock,
    query_low_or_oos_skus,
    query_picking_efficiency,
    query_stock_count_discrepancies,
    query_zone_capacity_utilization,
)


def query_daily_priorities(
    conn: sqlite3.Connection,
    target_date: date,
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Prioritize overdue work and operational risks for today (Activity 10)."""
    inbound = query_inbound_deliveries_due_today(conn, target_date=target_date, warehouse_id=warehouse_id)
    outbound_risk = query_at_risk_outbound_orders(conn, target_date=target_date, warehouse_id=warehouse_id)
    low_stock = query_low_or_oos_skus(conn, managed_warehouse_id=warehouse_id)
    zones = query_zone_capacity_utilization(conn, warehouse_id=warehouse_id)
    ageing = query_ageing_and_expiring_stock(conn, target_date=target_date, warehouse_id=warehouse_id)
    counts = query_stock_count_discrepancies(conn, warehouse_id=warehouse_id)
    shifts = query_shift_workload_balance(conn, target_date=target_date, warehouse_id=warehouse_id)

    priorities: list[dict[str, Any]] = []

    for d in inbound["deliveries"]:
        if d["status"] == "OVERDUE":
            priorities.append(
                {
                    "severity": "CRITICAL",
                    "rank_score": 100,
                    "category": "OVERDUE_INBOUND",
                    "reference_id": d["delivery_id"],
                    "summary": (
                        f"Overdue inbound delivery {d['delivery_id']} ({d['sku_id']} - {d['sku_name']}, "
                        f"{d['ordered_qty']} {d['unit']}) was expected at {d['expected_at']}."
                    ),
                    "recommended_action": "Schedule/expedite inbound dock slot and assign unloading task.",
                }
            )

    for o in outbound_risk["at_risk_orders"]:
        priorities.append(
            {
                "severity": "CRITICAL",
                "rank_score": 95 if o["priority"] == "URGENT" else 90,
                "category": "AT_RISK_OUTBOUND",
                "reference_id": o["order_id"],
                "summary": (
                    f"Outbound order {o['order_id']} ({o['sku_id']} - {o['sku_name']}, "
                    f"qty {o['ordered_qty']}, priority {o['priority']}) due {o['dispatch_deadline']}: "
                    f"{'; '.join(o['risk_reasons'])}."
                ),
                "recommended_action": "Reprioritize picking, resolve stock blocker, or book dispatch dock slot.",
            }
        )

    for item in low_stock["low_or_oos_skus"]:
        is_oos = item["status"] == "OUT_OF_STOCK"
        priorities.append(
            {
                "severity": "CRITICAL" if is_oos else "HIGH",
                "rank_score": 88 if is_oos else 75,
                "category": "LOW_OR_OOS_STOCK",
                "reference_id": item["sku_id"],
                "summary": (
                    f"{item['sku_id']} ({item['name']}) is {item['status']}: "
                    f"{item['available_qty']} available vs {item['min_stock_level']} min."
                ),
                "recommended_action": "Replenish from reserve if available or expedite inbound PO.",
            }
        )

    for sh in shifts["shifts"]:
        if sh["balance_status"] != "BALANCED":
            priorities.append(
                {
                    "severity": "HIGH",
                    "rank_score": 72,
                    "category": "SHIFT_IMBALANCE",
                    "reference_id": sh["shift_name"],
                    "summary": (
                        f"{sh['shift_name']} shift on {sh['shift_date']} is {sh['balance_status']}: "
                        f"{sh['total_assigned_hours']}h assigned vs {sh['total_capacity_hours']}h capacity ({sh['utilization_pct']}%)."
                    ),
                    "recommended_action": "Request shift coverage or reassign workload.",
                }
            )

    for b in ageing["near_expiry_batches"]:
        priorities.append(
            {
                "severity": "HIGH" if b["days_to_expiry"] <= 7 else "MEDIUM",
                "rank_score": 70 if b["days_to_expiry"] <= 7 else 55,
                "category": "NEAR_EXPIRY_STOCK",
                "reference_id": b["batch_id"],
                "summary": (
                    f"Batch {b['batch_id']} ({b['sku_id']} - {b['sku_name']}, {b['on_hand_qty']} {b['unit']} in {b['bin_id']}) "
                    f"expires on {b['expiry_date']} ({b['days_to_expiry']} days left)."
                ),
                "recommended_action": "Prioritize FEFO dispatch, inspection, or quarantine/disposal review.",
            }
        )

    for z in zones["nearly_full_zones"]:
        priorities.append(
            {
                "severity": "MEDIUM",
                "rank_score": 60,
                "category": "ZONE_CAPACITY",
                "reference_id": z["zone"],
                "summary": (
                    f"Zone {z['zone']} is at {z['utilization_pct']}% capacity "
                    f"({z['occupied_units']}/{z['total_capacity']} units)."
                ),
                "recommended_action": "Replenish picking bins or transfer overflow reserve stock.",
            }
        )

    for c in counts["discrepancies"]:
        priorities.append(
            {
                "severity": "MEDIUM",
                "rank_score": 58,
                "category": "STOCK_COUNT_DISCREPANCY",
                "reference_id": c["count_id"],
                "summary": (
                    f"Count {c['count_id']} ({c['sku_id']} - {c['sku_name']} in {c['bin_id']}): "
                    f"expected {c['expected_qty']}, counted {c['counted_qty']} (variance {c['variance']})."
                ),
                "recommended_action": "Assign cycle count verification or raise stock adjustment request.",
            }
        )

    overdue_tasks = conn.execute(
        """
        SELECT task_id, task_type, description, priority, due_date
        FROM tasks
        WHERE status != 'CLOSED' AND due_date IS NOT NULL AND due_date < ?;
        """,
        (target_date.isoformat(),),
    ).fetchall()
    for ot in overdue_tasks:
        priorities.append(
            {
                "severity": "HIGH",
                "rank_score": 82,
                "category": "OVERDUE_TASK",
                "reference_id": ot["task_id"],
                "summary": f"Overdue task {ot['task_id']} ({ot['task_type']}, due {ot['due_date']}): {ot['description']}",
                "recommended_action": "Update, reassign, or escalate overdue task.",
            }
        )

    priorities.sort(key=lambda x: x["rank_score"], reverse=True)
    return {
        "warehouse_id": warehouse_id,
        "reference_date": target_date.isoformat(),
        "priority_count": len(priorities),
        "priorities": priorities,
    }


def validate_maintenance_safety_ticket(
    conn: sqlite3.Connection,
    category: str,
    zone_or_equipment: str,
    description: str,
    priority: str = "HIGH",
    owner: str | None = None,
    due_date: str | None = None,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Validate Activity 28 (maintenance or safety ticket in WH-01)."""
    cat = category.strip().upper()
    if cat not in {"MAINTENANCE", "SAFETY"}:
        raise ValueError("category must be MAINTENANCE or SAFETY.")
    prio = priority.strip().upper()
    if prio not in {"LOW", "NORMAL", "HIGH", "URGENT"}:
        raise ValueError("priority must be LOW, NORMAL, HIGH, or URGENT.")
    if not zone_or_equipment.strip():
        raise ValueError("zone_or_equipment is required.")
    if not description.strip():
        raise ValueError("description is required.")

    # Reject explicit WH-02 references to keep operational actions scoped to WH-01.
    if "WH-02" in zone_or_equipment.upper() or "BIN-WH2" in zone_or_equipment.upper():
        raise ValueError(f"Location '{zone_or_equipment}' is outside managed warehouse {managed_warehouse_id}.")

    staff_member = (
        resolve_staff_member(conn, owner, require_available=True) if owner and owner.strip() else None
    )
    resolved_due = due_date.strip()[:10] if due_date and due_date.strip() else get_settings().effective_today.isoformat()
    return {
        "category": cat,
        "zone_or_equipment": zone_or_equipment.strip(),
        "priority": prio,
        "description": description.strip(),
        "due_date": resolved_due,
        "notes": notes.strip(),
        "owner_staff_id": staff_member["staff_id"] if staff_member else None,
        "owner_name": staff_member["name"] if staff_member else "Unassigned",
    }


def raise_maintenance_safety_ticket(
    conn: sqlite3.Connection,
    category: str,
    zone_or_equipment: str,
    description: str,
    priority: str = "HIGH",
    owner: str | None = None,
    due_date: str | None = None,
    notes: str = "",
    managed_warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 28 maintenance or safety ticket."""
    v = validate_maintenance_safety_ticket(
        conn,
        category=category,
        zone_or_equipment=zone_or_equipment,
        description=description,
        priority=priority,
        owner=owner,
        due_date=due_date,
        notes=notes,
        managed_warehouse_id=managed_warehouse_id,
    )
    ticket_id = f"TKT-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO tickets (
            ticket_id, category, zone_or_equipment, priority, description,
            owner_staff_id, due_date, status, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            ticket_id,
            v["category"],
            v["zone_or_equipment"],
            v["priority"],
            v["description"],
            v["owner_staff_id"],
            v["due_date"],
            "OPEN",
            v["notes"],
            now_iso,
            now_iso,
        ),
    )
    return {
        "reference_id": ticket_id,
        "category": v["category"],
        "zone_or_equipment": v["zone_or_equipment"],
        "priority": v["priority"],
        "description": v["description"],
        "due_date": v["due_date"],
        "owner_staff_id": v["owner_staff_id"],
        "status": "OPEN",
        "notes": v["notes"],
        "created_at": now_iso,
    }


def validate_task_or_ticket_update(
    conn: sqlite3.Connection,
    ref_id: str,
    status: str,
    notes: str,
    owner: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Validate Activity 29 (update, close, or escalate an existing task or ticket)."""
    target_status = status.strip().upper()
    if target_status not in {"OPEN", "IN_PROGRESS", "ESCALATED", "CLOSED"}:
        raise ValueError("status must be OPEN, IN_PROGRESS, ESCALATED, or CLOSED.")
    if not notes.strip():
        raise ValueError("notes are required when updating, closing, or escalating a task/ticket.")

    rid = ref_id.strip().upper()
    task = conn.execute(
        "SELECT task_id, status, owner_staff_id, due_date FROM tasks WHERE UPPER(task_id) = ?;",
        (rid,),
    ).fetchone()
    ticket = (
        None
        if task
        else conn.execute(
            "SELECT ticket_id, status, owner_staff_id, due_date FROM tickets WHERE UPPER(ticket_id) = ?;",
            (rid,),
        ).fetchone()
    )
    if not task and not ticket:
        raise ValueError(f"Unknown task or ticket ID '{ref_id}'.")

    staff_member = (
        resolve_staff_member(conn, owner, require_available=True) if owner and owner.strip() else None
    )
    existing = task or ticket
    resolved_due = due_date.strip()[:10] if due_date and due_date.strip() else existing["due_date"]
    return {
        "ref_id": existing["task_id"] if task else existing["ticket_id"],
        "record_type": "TASK" if task else "TICKET",
        "old_status": existing["status"],
        "new_status": target_status,
        "due_date": resolved_due,
        "owner_staff_id": staff_member["staff_id"] if staff_member else existing["owner_staff_id"],
        "owner_name": staff_member["name"] if staff_member else None,
        "notes": notes.strip(),
    }


def update_task_or_ticket(
    conn: sqlite3.Connection,
    ref_id: str,
    status: str,
    notes: str,
    owner: str | None = None,
    due_date: str | None = None,
) -> dict[str, Any]:
    """Persist Activity 29 status, notes, due_date, and owner update cleanly without overwriting descriptions."""
    v = validate_task_or_ticket_update(
        conn, ref_id=ref_id, status=status, notes=notes, owner=owner, due_date=due_date
    )
    now_iso = datetime.now().isoformat(timespec="seconds")
    if v["record_type"] == "TASK":
        conn.execute(
            "UPDATE tasks SET status = ?, owner_staff_id = ?, notes = ?, due_date = ?, updated_at = ? WHERE task_id = ?;",
            (v["new_status"], v["owner_staff_id"], v["notes"], v["due_date"], now_iso, v["ref_id"]),
        )
    else:
        conn.execute(
            "UPDATE tickets SET status = ?, owner_staff_id = ?, notes = ?, due_date = ?, updated_at = ? WHERE ticket_id = ?;",
            (v["new_status"], v["owner_staff_id"], v["notes"], v["due_date"], now_iso, v["ref_id"]),
        )
    return {
        "reference_id": v["ref_id"],
        "record_type": v["record_type"],
        "old_status": v["old_status"],
        "status": v["new_status"],
        "due_date": v["due_date"],
        "owner_staff_id": v["owner_staff_id"],
        "notes": v["notes"],
        "updated_at": now_iso,
    }


def validate_daily_summary(
    conn: sqlite3.Connection,
    target_date: date,
    recipient: str = "Operations Manager",
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Build deterministic Activity 30 daily summary preview from Insights 01-09."""
    if not recipient.strip():
        raise ValueError("Recipient is required.")
    inbound = query_inbound_deliveries_due_today(conn, target_date=target_date, warehouse_id=warehouse_id)
    variance = query_yesterday_volume_variance(conn, target_date=target_date, warehouse_id=warehouse_id)
    outbound_risk = query_at_risk_outbound_orders(conn, target_date=target_date, warehouse_id=warehouse_id)
    low_stock = query_low_or_oos_skus(conn, managed_warehouse_id=warehouse_id)
    zones = query_zone_capacity_utilization(conn, warehouse_id=warehouse_id)
    ageing = query_ageing_and_expiring_stock(conn, target_date=target_date, warehouse_id=warehouse_id)
    counts = query_stock_count_discrepancies(conn, warehouse_id=warehouse_id)
    picking = query_picking_efficiency(conn, target_date=target_date, warehouse_id=warehouse_id)
    shifts = query_shift_workload_balance(conn, target_date=target_date, warehouse_id=warehouse_id)

    return {
        "warehouse_id": warehouse_id,
        "reference_date": target_date.isoformat(),
        "recipient": recipient.strip(),
        "subject": f"[{warehouse_id}] Daily Warehouse Performance Summary - {target_date.isoformat()}",
        "metrics": {
            "inbound_due_or_overdue": inbound["open_or_overdue_count"],
            "inbound_overdue": inbound["overdue_count"],
            "yesterday_receiving_variance_units": variance["receiving"]["variance_units"],
            "yesterday_dispatch_variance_units": variance["dispatch"]["variance_units"],
            "at_risk_outbound_orders": outbound_risk["at_risk_count"],
            "low_or_oos_skus": low_stock["low_or_oos_count"],
            "nearly_full_zones": zones["nearly_full_count"],
            "near_expiry_batches": ageing["near_expiry_count"],
            "count_discrepancies": counts["discrepancy_count"],
            "units_per_labour_hour": picking["units_per_labour_hour"],
            "pick_accuracy_pct": picking["pick_accuracy_pct"],
            "flagged_shifts": shifts["flagged_shifts"],
        },
    }


def send_daily_summary(
    conn: sqlite3.Connection,
    target_date: date,
    recipient: str = "Operations Manager",
    warehouse_id: str = "WH-01",
) -> dict[str, Any]:
    """Persist Activity 30 mock daily performance summary notification."""
    v = validate_daily_summary(conn, target_date=target_date, recipient=recipient, warehouse_id=warehouse_id)
    notif_id = f"NTF-{uuid4().hex[:6].upper()}"
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """
        INSERT INTO notifications (notification_id, recipient, subject, payload_json, sent_at)
        VALUES (?, ?, ?, ?, ?);
        """,
        (notif_id, v["recipient"], v["subject"], json.dumps(v["metrics"]), now_iso),
    )
    return {
        "reference_id": notif_id,
        "recipient": v["recipient"],
        "subject": v["subject"],
        "status": "SENT",
        "sent_at": now_iso,
        "metrics": v["metrics"],
    }


def query_staff_and_shifts_list(conn: sqlite3.Connection, target_date: date) -> dict[str, Any]:
    """Return all active warehouse staff/operators with availability, workload, and shifts for target_date."""
    staff_rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT st.staff_id, st.name, st.role, st.active, st.availability,
                   sh.shift_id AS today_shift_id,
                   sh.shift_name AS today_shift,
                   sh.assigned_hours AS today_assigned_hours,
                   sh.capacity_hours AS today_capacity_hours,
                   sh.status AS today_shift_status
            FROM staff st
            LEFT JOIN shifts sh ON sh.staff_id = st.staff_id AND sh.shift_date = ?
            ORDER BY st.staff_id ASC;
            """,
            (target_date.isoformat(),),
        ).fetchall()
    ]
    shift_rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT sh.shift_id, sh.staff_id, st.name AS staff_name, st.role, st.availability,
                   sh.shift_date, sh.shift_name, sh.capacity_hours, sh.assigned_hours, sh.status
            FROM shifts sh
            JOIN staff st ON st.staff_id = sh.staff_id
            WHERE sh.shift_date = ?
            ORDER BY sh.shift_name, st.staff_id;
            """,
            (target_date.isoformat(),),
        ).fetchall()
    ]
    return {
        "reference_date": target_date.isoformat(),
        "staff_count": len(staff_rows),
        "staff": staff_rows,
        "today_shifts": shift_rows,
    }


def query_persisted_records_and_audit(
    conn: sqlite3.Connection,
    reference_id: str | None = None,
    limit: int = 15,
) -> dict[str, Any]:
    """Look up a specific reference ID (TASK/TKT/REQ/APT/DSC/SHP/NTF) or return recent persisted records & audit logs."""
    if reference_id and reference_id.strip():
        rid = reference_id.strip().upper()
        lookups = [
            ("task", "SELECT t.*, st.name AS owner_name FROM tasks t LEFT JOIN staff st ON st.staff_id = t.owner_staff_id WHERE UPPER(t.task_id) = ?;"),
            ("ticket", "SELECT tk.*, st.name AS owner_name FROM tickets tk LEFT JOIN staff st ON st.staff_id = tk.owner_staff_id WHERE UPPER(tk.ticket_id) = ?;"),
            ("stock_request", "SELECT * FROM stock_requests WHERE UPPER(request_id) = ?;"),
            ("dock_appointment", "SELECT * FROM dock_appointments WHERE UPPER(appointment_id) = ?;"),
            ("gr_discrepancy", "SELECT * FROM gr_discrepancies WHERE UPPER(discrepancy_id) = ?;"),
            ("shipment", "SELECT * FROM shipments WHERE UPPER(shipment_id) = ?;"),
            ("notification", "SELECT * FROM notifications WHERE UPPER(notification_id) = ?;"),
        ]
        for rec_type, sql in lookups:
            row = conn.execute(sql, (rid,)).fetchone()
            if row:
                audits = [
                    dict(a)
                    for a in conn.execute(
                        "SELECT * FROM audit_logs WHERE UPPER(COALESCE(reference_id, '')) = ? ORDER BY created_at DESC;",
                        (rid,),
                    ).fetchall()
                ]
                return {"found": True, "record_type": rec_type, "record": dict(row), "audit_logs": audits}
        return {"found": False, "reference_id": rid, "record": None, "audit_logs": []}

    return {
        "tasks": [
            dict(r)
            for r in conn.execute(
                """
                SELECT t.task_id, t.task_type, t.description, t.status, t.priority, t.due_date,
                       t.sku_id, s.name AS sku_name, t.qty, t.owner_staff_id, st.name AS owner_name,
                       t.notes, t.created_at, t.updated_at
                FROM tasks t
                LEFT JOIN skus s ON s.sku_id = t.sku_id
                LEFT JOIN staff st ON st.staff_id = t.owner_staff_id
                ORDER BY t.created_at DESC LIMIT ?;
                """,
                (limit,),
            ).fetchall()
        ],
        "tickets": [
            dict(r)
            for r in conn.execute(
                """
                SELECT tk.ticket_id, tk.category, tk.zone_or_equipment, tk.priority, tk.description,
                       tk.due_date, tk.status, tk.notes, tk.owner_staff_id, st.name AS owner_name,
                       tk.created_at, tk.updated_at
                FROM tickets tk
                LEFT JOIN staff st ON st.staff_id = tk.owner_staff_id
                ORDER BY tk.created_at DESC LIMIT ?;
                """,
                (limit,),
            ).fetchall()
        ],
        "stock_requests": [
            dict(r)
            for r in conn.execute("SELECT * FROM stock_requests ORDER BY created_at DESC LIMIT ?;", (limit,)).fetchall()
        ],
        "dock_appointments": [
            dict(r)
            for r in conn.execute("SELECT * FROM dock_appointments ORDER BY slot_start DESC LIMIT ?;", (limit,)).fetchall()
        ],
        "shipments": [
            dict(r)
            for r in conn.execute("SELECT * FROM shipments ORDER BY dispatched_at DESC LIMIT ?;", (limit,)).fetchall()
        ],
        "recent_audit_logs": [
            dict(r)
            for r in conn.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?;", (limit,)).fetchall()
        ],
    }


def query_skus_and_bins_overview(conn: sqlite3.Connection, warehouse_id: str = "WH-01") -> dict[str, Any]:
    """List SKUs, item names, minimum levels, and bin locations/stocks for warehouse lookup questions."""
    skus = [
        dict(r)
        for r in conn.execute(
            """
            SELECT s.sku_id, s.name, s.min_stock_level, s.unit,
                   COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                                     THEN ib.on_hand_qty ELSE 0 END), 0) AS on_hand_qty,
                   COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                                     THEN ib.reserved_qty ELSE 0 END), 0) AS reserved_qty,
                   COALESCE(SUM(CASE WHEN b.warehouse_id = ? AND ib.qc_status = 'PASSED'
                                     THEN ib.on_hand_qty - ib.reserved_qty ELSE 0 END), 0) AS available_qty
            FROM skus s
            LEFT JOIN inventory_batches ib ON ib.sku_id = s.sku_id
            LEFT JOIN bins b ON b.bin_id = ib.bin_id
            GROUP BY s.sku_id, s.name, s.min_stock_level, s.unit
            ORDER BY s.sku_id ASC;
            """,
            (warehouse_id, warehouse_id, warehouse_id),
        ).fetchall()
    ]
    bins = [
        dict(r)
        for r in conn.execute(
            "SELECT bin_id, warehouse_id, zone, bin_type, capacity_units, occupied_units FROM bins ORDER BY warehouse_id, bin_id;"
        ).fetchall()
    ]
    return {"warehouse_id": warehouse_id, "skus_count": len(skus), "skus": skus, "bins": bins}


def query_orders_batches_and_logs(conn: sqlite3.Connection, limit: int = 25) -> dict[str, Any]:
    """Return Purchase Orders, Inventory Batches, Stock Counts, and Pick Logs (labour hours) across ERP/WMS."""
    purchase_orders = [
        dict(r)
        for r in conn.execute(
            """
            SELECT po.po_id, po.sku_id, s.name AS sku_name, po.ordered_qty, s.unit, po.due_date, po.status
            FROM purchase_orders po
            JOIN skus s ON s.sku_id = po.sku_id
            ORDER BY po.due_date DESC LIMIT ?;
            """,
            (limit,),
        ).fetchall()
    ]
    inventory_batches = [
        dict(r)
        for r in conn.execute(
            """
            SELECT ib.batch_id, ib.sku_id, s.name AS sku_name, ib.bin_id, b.warehouse_id, b.zone,
                   ib.on_hand_qty, ib.reserved_qty, (ib.on_hand_qty - ib.reserved_qty) AS available_qty,
                   ib.received_date, ib.expiry_date, ib.qc_status
            FROM inventory_batches ib
            JOIN skus s ON s.sku_id = ib.sku_id
            JOIN bins b ON b.bin_id = ib.bin_id
            ORDER BY ib.expiry_date IS NULL, ib.expiry_date ASC, ib.batch_id ASC;
            """
        ).fetchall()
    ]
    stock_counts = [
        dict(r)
        for r in conn.execute(
            """
            SELECT sc.count_id, sc.sku_id, s.name AS sku_name, sc.bin_id,
                   sc.expected_qty, sc.counted_qty, (sc.counted_qty - sc.expected_qty) AS variance,
                   sc.counted_at, sc.verified
            FROM stock_counts sc
            JOIN skus s ON s.sku_id = sc.sku_id
            ORDER BY sc.counted_at DESC;
            """
        ).fetchall()
    ]
    pick_logs = [
        dict(r)
        for r in conn.execute(
            """
            SELECT pl.pick_id, pl.order_id, oo.sku_id, pl.staff_id, st.name AS staff_name,
                   pl.picked_qty, pl.expected_qty, pl.labour_hours, pl.picked_at
            FROM pick_logs pl
            JOIN outbound_orders oo ON oo.order_id = pl.order_id
            JOIN staff st ON st.staff_id = pl.staff_id
            ORDER BY pl.picked_at DESC LIMIT ?;
            """,
            (limit,),
        ).fetchall()
    ]
    return {
        "purchase_orders": purchase_orders,
        "inventory_batches": inventory_batches,
        "stock_counts": stock_counts,
        "pick_logs": pick_logs,
    }
