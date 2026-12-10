"""Read-only Insight tools covering all 10 mandatory insight activities (01-10)."""

from __future__ import annotations

from datetime import date
from typing import Any

from langchain_core.tools import tool

from apps.agents.tools.guardrails import execute_guarded_read
from apps.helpers.config import get_settings
from apps.services.mock_systems.erp_oms import (
    query_at_risk_outbound_orders,
    query_yesterday_volume_variance,
)
from apps.services.mock_systems.service_desk import (
    query_daily_priorities,
    query_orders_batches_and_logs,
    query_persisted_records_and_audit,
    query_skus_and_bins_overview,
    query_staff_and_shifts_list,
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


def _resolve_date(reference_date: str | None) -> date:
    if reference_date and reference_date.strip():
        return date.fromisoformat(reference_date.strip())
    return get_settings().effective_today


@tool
def get_inbound_deliveries_status(reference_date: str | None = None) -> dict[str, Any]:
    """Activity 01: Check inbound deliveries due or overdue today, including expected time, carrier, SKU, and status."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_inbound_deliveries_status",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "reference_date": target.isoformat()},
        fn=lambda conn: query_inbound_deliveries_due_today(
            conn, target_date=target, warehouse_id=settings.managed_warehouse_id
        ),
    )


@tool
def get_yesterday_volume_variance(reference_date: str | None = None) -> dict[str, Any]:
    """Activity 02: Compare yesterday's receiving and dispatch volumes against planned targets with exact variance."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_yesterday_volume_variance",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "reference_date": target.isoformat()},
        fn=lambda conn: query_yesterday_volume_variance(
            conn, target_date=target, warehouse_id=settings.managed_warehouse_id
        ),
    )


@tool
def get_at_risk_outbound_orders(reference_date: str | None = None) -> dict[str, Any]:
    """Activity 03: Identify outbound orders at risk of missing dispatch deadlines and explain the exact blocker reasons."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_at_risk_outbound_orders",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "reference_date": target.isoformat()},
        fn=lambda conn: query_at_risk_outbound_orders(
            conn, target_date=target, warehouse_id=settings.managed_warehouse_id
        ),
    )


@tool
def get_low_or_oos_skus() -> dict[str, Any]:
    """Activity 04: Retrieve SKUs out of stock or below minimum levels, plus low picking bins and reserve sources in WH-01."""
    settings = get_settings()
    return execute_guarded_read(
        tool_name="get_low_or_oos_skus",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id},
        fn=lambda conn: query_low_or_oos_skus(conn, managed_warehouse_id=settings.managed_warehouse_id),
    )


@tool
def get_zone_capacity_utilization(threshold_pct: float = 85.0) -> dict[str, Any]:
    """Activity 05: Check which storage zones are nearly full, showing occupied vs total bin capacity."""
    settings = get_settings()
    return execute_guarded_read(
        tool_name="get_zone_capacity_utilization",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "threshold_pct": threshold_pct},
        fn=lambda conn: query_zone_capacity_utilization(
            conn, warehouse_id=settings.managed_warehouse_id, threshold_pct=threshold_pct
        ),
    )


@tool
def get_ageing_and_expiring_stock(
    expiry_days: int = 30,
    ageing_days: int = 60,
    reference_date: str | None = None,
) -> dict[str, Any]:
    """Activity 06: Find ageing, slow-moving, or near-expiry stock batches with age in days and expiry dates."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_ageing_and_expiring_stock",
        agent_name="insights_agent",
        payload={
            "warehouse_id": settings.managed_warehouse_id,
            "reference_date": target.isoformat(),
            "expiry_days": expiry_days,
            "ageing_days": ageing_days,
        },
        fn=lambda conn: query_ageing_and_expiring_stock(
            conn,
            target_date=target,
            warehouse_id=settings.managed_warehouse_id,
            expiry_days=expiry_days,
            ageing_days=ageing_days,
        ),
    )


@tool
def get_stock_count_discrepancies() -> dict[str, Any]:
    """Activity 07: List SKUs with stock-count discrepancies showing expected vs counted quantities and variance."""
    settings = get_settings()
    return execute_guarded_read(
        tool_name="get_stock_count_discrepancies",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id},
        fn=lambda conn: query_stock_count_discrepancies(conn, warehouse_id=settings.managed_warehouse_id),
    )


@tool
def get_picking_efficiency(lookback_days: int = 14, reference_date: str | None = None) -> dict[str, Any]:
    """Activity 08: Calculate picking efficiency (units picked per labour hour, pick accuracy %, and operator breakdown)."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_picking_efficiency",
        agent_name="insights_agent",
        payload={
            "warehouse_id": settings.managed_warehouse_id,
            "reference_date": target.isoformat(),
            "lookback_days": lookback_days,
        },
        fn=lambda conn: query_picking_efficiency(
            conn,
            target_date=target,
            lookback_days=lookback_days,
            warehouse_id=settings.managed_warehouse_id,
        ),
    )


@tool
def get_shift_workload_balance(reference_date: str | None = None) -> dict[str, Any]:
    """Activity 09: Check whether any shifts are understaffed or overloaded by comparing workload hours to staff capacity."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_shift_workload_balance",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "reference_date": target.isoformat()},
        fn=lambda conn: query_shift_workload_balance(
            conn, target_date=target, warehouse_id=settings.managed_warehouse_id
        ),
    )


@tool
def get_daily_priorities(reference_date: str | None = None) -> dict[str, Any]:
    """Activity 10: Prioritize what the warehouse manager should address first today based on overdue work and operational risks."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="get_daily_priorities",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "reference_date": target.isoformat()},
        fn=lambda conn: query_daily_priorities(
            conn, target_date=target, warehouse_id=settings.managed_warehouse_id
        ),
    )


@tool
def list_warehouse_staff(reference_date: str | None = None) -> dict[str, Any]:
    """List all warehouse staff/operators/users with their IDs, names, roles, and scheduled shifts."""
    settings = get_settings()
    target = _resolve_date(reference_date)
    return execute_guarded_read(
        tool_name="list_warehouse_staff",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id, "reference_date": target.isoformat()},
        fn=lambda conn: query_staff_and_shifts_list(conn, target_date=target),
    )


@tool
def lookup_persisted_records_and_audit(reference_id: str | None = None, limit: int = 15) -> dict[str, Any]:
    """Verify a created task/ticket/request/dock/shipment ID exists or list recent persisted tasks, requests, tickets, and audit logs."""
    return execute_guarded_read(
        tool_name="lookup_persisted_records_and_audit",
        agent_name="insights_agent",
        payload={"reference_id": reference_id, "limit": limit},
        fn=lambda conn: query_persisted_records_and_audit(conn, reference_id=reference_id, limit=limit),
    )


@tool
def list_skus_and_bins() -> dict[str, Any]:
    """List all SKUs (with item names, stock levels, min thresholds) and warehouse bins."""
    settings = get_settings()
    return execute_guarded_read(
        tool_name="list_skus_and_bins",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id},
        fn=lambda conn: query_skus_and_bins_overview(conn, warehouse_id=settings.managed_warehouse_id),
    )


@tool
def list_orders_batches_and_logs(limit: int = 25) -> dict[str, Any]:
    """List Purchase Orders, Inventory Batches (expiry/QC), Stock Counts, and Pick Logs (labour hours)."""
    return execute_guarded_read(
        tool_name="list_orders_batches_and_logs",
        agent_name="insights_agent",
        payload={"limit": limit},
        fn=lambda conn: query_orders_batches_and_logs(conn, limit=limit),
    )


INSIGHTS_TOOLS = [
    get_inbound_deliveries_status,
    get_yesterday_volume_variance,
    get_at_risk_outbound_orders,
    get_low_or_oos_skus,
    get_zone_capacity_utilization,
    get_ageing_and_expiring_stock,
    get_stock_count_discrepancies,
    get_picking_efficiency,
    get_shift_workload_balance,
    get_daily_priorities,
    list_warehouse_staff,
    lookup_persisted_records_and_audit,
    list_skus_and_bins,
    list_orders_batches_and_logs,
]
