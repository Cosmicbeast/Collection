"""Read-only inspection endpoints for tasks, requests, tickets, shipments, audit logs, and warehouse data."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from apps.helpers.config import get_settings
from apps.services.mock_systems.service_desk import (
    query_orders_batches_and_logs,
    query_skus_and_bins_overview,
    query_staff_and_shifts_list,
)
from apps.services.stores.sqlite_db.database import get_db_connection
from apps.services.stores.sqlite_db.seed import seed_database

audit_router = APIRouter(prefix="/audit", tags=["audit"])


@audit_router.get("/logs")
def list_audit_logs(limit: int = 50) -> list[dict[str, Any]]:
    """Return recent agent/tool audit log entries."""
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?;",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


@audit_router.get("/tasks")
def list_tasks(limit: int = 50) -> list[dict[str, Any]]:
    """Return persisted warehouse tasks joined with staff and SKU names."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT t.*, st.name AS owner_name, s.name AS sku_name
            FROM tasks t
            LEFT JOIN staff st ON st.staff_id = t.owner_staff_id
            LEFT JOIN skus s ON s.sku_id = t.sku_id
            ORDER BY t.created_at DESC LIMIT ?;
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


@audit_router.get("/summary")
def get_persisted_records(limit: int = 50) -> dict[str, list[dict[str, Any]]]:
    """Return recent persisted records across tasks, requests, docks, discrepancies, shipments, tickets, notifications, and audit logs."""
    with get_db_connection() as conn:
        return {
            "tasks": [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT t.task_id, t.task_type, t.ref_id, t.description, t.status, t.priority, t.due_date,
                           t.sku_id, s.name AS sku_name, s.unit AS sku_unit, t.qty, t.source_bin_id, t.dest_bin_id,
                           t.owner_staff_id, st.name AS owner_name, st.role AS owner_role, t.notes, t.created_at, t.updated_at
                    FROM tasks t
                    LEFT JOIN staff st ON st.staff_id = t.owner_staff_id
                    LEFT JOIN skus s ON s.sku_id = t.sku_id
                    ORDER BY t.created_at DESC LIMIT ?;
                    """,
                    (limit,),
                ).fetchall()
            ],
            "stock_requests": [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT sr.*, s.name AS sku_name
                    FROM stock_requests sr
                    LEFT JOIN skus s ON s.sku_id = sr.sku_id
                    ORDER BY sr.created_at DESC LIMIT ?;
                    """,
                    (limit,),
                ).fetchall()
            ],
            "dock_appointments": [
                dict(r)
                for r in conn.execute("SELECT * FROM dock_appointments ORDER BY slot_start DESC LIMIT ?;", (limit,)).fetchall()
            ],
            "gr_discrepancies": [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT gd.*, s.name AS sku_name
                    FROM gr_discrepancies gd
                    LEFT JOIN skus s ON s.sku_id = gd.sku_id
                    ORDER BY gd.created_at DESC LIMIT ?;
                    """,
                    (limit,),
                ).fetchall()
            ],
            "shipments": [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT sh.*, oo.sku_id, oo.ordered_qty, oo.priority,
                           oo.dispatch_deadline AS planned_dispatch_at
                    FROM shipments sh
                    LEFT JOIN outbound_orders oo ON oo.order_id = sh.order_id
                    ORDER BY sh.dispatched_at DESC LIMIT ?;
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
                           st.role AS owner_role, tk.created_at, tk.updated_at
                    FROM tickets tk
                    LEFT JOIN staff st ON st.staff_id = tk.owner_staff_id
                    ORDER BY tk.created_at DESC LIMIT ?;
                    """,
                    (limit,),
                ).fetchall()
            ],
            "notifications": [
                dict(r)
                for r in conn.execute("SELECT * FROM notifications ORDER BY sent_at DESC LIMIT ?;", (limit,)).fetchall()
            ],
            "audit_logs": [
                dict(r)
                for r in conn.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?;", (limit,)).fetchall()
            ],
        }


@audit_router.get("/warehouse")
def get_warehouse_snapshot() -> dict[str, Any]:
    """Return live warehouse inventory, orders, batches, counts, picks, and staff/shifts for UI inspection."""
    settings = get_settings()
    today = settings.effective_today
    with get_db_connection() as conn:
        inv = query_skus_and_bins_overview(conn, warehouse_id=settings.managed_warehouse_id)
        details = query_orders_batches_and_logs(conn, limit=25)
        staff_info = query_staff_and_shifts_list(conn, target_date=today)
        daily_volume_targets = [
            dict(r)
            for r in conn.execute(
                "SELECT target_date, planned_receiving_units, planned_dispatch_units FROM daily_volume_targets ORDER BY target_date DESC LIMIT 16;"
            ).fetchall()
        ]
        deliveries = [
            dict(r)
            for r in conn.execute(
                """
                SELECT d.delivery_id, d.po_id, po.sku_id, s.name AS sku_name, po.ordered_qty,
                       d.carrier, d.expected_at, d.actual_at, d.status
                FROM deliveries d
                JOIN purchase_orders po ON po.po_id = d.po_id
                JOIN skus s ON s.sku_id = po.sku_id
                ORDER BY d.expected_at DESC LIMIT 25;
                """
            ).fetchall()
        ]
        outbound_orders = [
            dict(r)
            for r in conn.execute(
                """
                SELECT oo.order_id, oo.sku_id, s.name AS sku_name, oo.ordered_qty,
                       oo.dispatch_deadline, oo.priority, oo.status
                FROM outbound_orders oo
                JOIN skus s ON s.sku_id = oo.sku_id
                ORDER BY oo.dispatch_deadline DESC LIMIT 25;
                """
            ).fetchall()
        ]

    return {
        "warehouse_id": settings.managed_warehouse_id,
        "reference_date": today.isoformat(),
        "skus": inv["skus"],
        "bins": inv["bins"],
        "zones": inv["zones"],
        "docks": inv["docks"],
        "bin_skus": inv["bin_skus"],
        "purchase_orders": details["purchase_orders"],
        "inventory_batches": details["inventory_batches"],
        "stock_counts": details["stock_counts"],
        "pick_logs": details["pick_logs"],
        "daily_volume_targets": daily_volume_targets,
        "deliveries": deliveries,
        "outbound_orders": outbound_orders,
        "staff": staff_info["staff"],
        "today_shifts": staff_info["today_shifts"],
    }


@audit_router.post("/reset-seed")
def reset_demo_seed() -> dict[str, Any]:
    """Reset and re-seed the SQLite warehouse database relative to effective_today."""
    settings = get_settings()
    counts = seed_database(db_path=settings.resolved_db_path, reference_today=settings.effective_today)
    return {
        "status": "reset",
        "reference_date": settings.effective_today.isoformat(),
        **counts,
    }
