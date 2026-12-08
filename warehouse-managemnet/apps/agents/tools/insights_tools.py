"""Read-only Insight tools (Slice 1: Activity 04)."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from apps.agents.tools.guardrails import execute_guarded_read
from apps.helpers.config import get_settings
from apps.services.mock_systems.wms import query_low_or_oos_skus


@tool
def get_low_or_oos_skus() -> dict[str, Any]:
    """Retrieve SKUs that are out of stock or below minimum level, plus low picking bins and reserve stock sources in WH-01."""
    settings = get_settings()
    return execute_guarded_read(
        tool_name="get_low_or_oos_skus",
        agent_name="insights_agent",
        payload={"warehouse_id": settings.managed_warehouse_id},
        fn=lambda conn: query_low_or_oos_skus(
            conn,
            managed_warehouse_id=settings.managed_warehouse_id,
        ),
    )


INSIGHTS_TOOLS = [get_low_or_oos_skus]
