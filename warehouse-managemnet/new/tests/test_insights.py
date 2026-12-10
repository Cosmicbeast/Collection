"""Deterministic tests for all 10 read-only Insight activities (01-10)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda

from apps.agents.graph import WarehouseCopilotGraph
from apps.agents.models.schemas import CoordinatorResponse
from apps.agents.tools.insights_tools import (
    INSIGHTS_TOOLS,
    get_ageing_and_expiring_stock,
    get_at_risk_outbound_orders,
    get_daily_priorities,
    get_inbound_deliveries_status,
    get_low_or_oos_skus,
    get_picking_efficiency,
    get_shift_workload_balance,
    get_stock_count_discrepancies,
    get_yesterday_volume_variance,
    get_zone_capacity_utilization,
    list_orders_batches_and_logs,
    list_skus_and_bins,
    list_warehouse_staff,
    lookup_persisted_records_and_audit,
)
from apps.helpers.config import get_settings
from apps.services.stores.sqlite_db.database import get_db_connection
from apps.services.stores.sqlite_db.seed import seed_database

REF_TODAY = date(2026, 12, 8)


@pytest.fixture()
def seeded_insights_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    db_path = tmp_path / "warehouse.db"
    cp_path = tmp_path / "checkpoints.db"
    monkeypatch.setenv("DB_PATH", str(db_path))
    monkeypatch.setenv("CHECKPOINT_DB_PATH", str(cp_path))
    monkeypatch.setenv("DEMO_TODAY", REF_TODAY.isoformat())
    monkeypatch.setenv("SIMULATE_TOOL_FAILURE", "false")
    get_settings.cache_clear()

    seed_database(db_path=db_path, reference_today=REF_TODAY)
    yield db_path, cp_path
    get_settings.cache_clear()


def test_all_10_insight_tools_registered() -> None:
    assert len(INSIGHTS_TOOLS) == 14
    names = {t.name for t in INSIGHTS_TOOLS}
    assert {
        "get_inbound_deliveries_status",
        "get_yesterday_volume_variance",
        "get_at_risk_outbound_orders",
        "get_low_or_oos_skus",
        "get_zone_capacity_utilization",
        "get_ageing_and_expiring_stock",
        "get_stock_count_discrepancies",
        "get_picking_efficiency",
        "get_shift_workload_balance",
        "get_daily_priorities",
        "list_warehouse_staff",
        "lookup_persisted_records_and_audit",
        "list_skus_and_bins",
        "list_orders_batches_and_logs",
    } == names


def test_01_inbound_deliveries_due_or_overdue_today(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_inbound_deliveries_status.invoke({})
    assert res["reference_date"] == "2026-12-08"
    assert res["open_or_overdue_count"] == 2
    assert res["overdue_count"] == 1
    by_id = {d["delivery_id"]: d for d in res["deliveries"]}
    assert by_id["DEL-TODAY-1"]["status"] == "OVERDUE"
    assert by_id["DEL-TODAY-1"]["sku_name"] == "Barcode Scanner Pro"
    assert by_id["DEL-TODAY-2"]["status"] == "SCHEDULED"


def test_02_yesterday_volume_variance(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_yesterday_volume_variance.invoke({})
    assert res["date"] == "2026-12-07"
    assert res["receiving"]["planned_units"] == 200
    assert res["receiving"]["actual_units"] == 165
    assert res["receiving"]["variance_units"] == -35
    assert res["receiving"]["variance_pct"] == -17.5
    assert res["dispatch"]["planned_units"] == 180
    assert res["dispatch"]["actual_units"] == 150
    assert res["dispatch"]["variance_units"] == -30


def test_03_at_risk_outbound_orders(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_at_risk_outbound_orders.invoke({})
    assert res["at_risk_count"] == 2
    by_id = {o["order_id"]: o for o in res["at_risk_orders"]}
    assert "ORD-RISK-1" in by_id
    assert any("Insufficient available stock" in r for r in by_id["ORD-RISK-1"]["risk_reasons"])
    assert "ORD-RISK-2" in by_id
    assert by_id["ORD-RISK-2"]["priority"] == "URGENT"


def test_04_low_or_oos_skus(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_low_or_oos_skus.invoke({})
    assert res["low_or_oos_count"] == 3
    assert res["low_picking_bins_count"] == 4


def test_05_zone_capacity_excludes_wh02(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_zone_capacity_utilization.invoke({})
    zones = {z["zone"]: z for z in res["zones"]}
    assert "Z-EXT" not in zones  # WH-02 zone must not leak into WH-01 capacity
    assert set(zones.keys()) == {"Z-RES", "Z-PICK"}  # D8: sellable-storage only
    assert zones["Z-RES"]["status"] == "NEARLY_FULL"
    assert zones["Z-RES"]["occupied_units"] == 589
    assert zones["Z-RES"]["total_capacity"] == 641
    assert zones["Z-RES"]["occupied_bins"] == 10
    assert zones["Z-RES"]["bin_count"] == 11
    assert res["blocked_zones_count"] >= 1
    assert any(ns["zone"] == "Z-QRN" for ns in res["non_sellable_areas"])


def test_06_ageing_slow_moving_and_near_expiry(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_ageing_and_expiring_stock.invoke({})
    exp_skus = {b["sku_id"] for b in res["near_expiry_batches"]}
    assert {"SKU-16", "SKU-17"}.issubset(exp_skus)
    assert res["already_expired_count"] == 1
    assert res["already_expired_batches"][0]["batch_id"] == "BAT-024"

    slow_skus = {b["sku_id"]: b for b in res["ageing_or_slow_batches"]}
    assert "SKU-10" in slow_skus
    assert "SKU-11" in slow_skus
    assert "AGEING" in slow_skus["SKU-10"]["flags"]
    assert "SLOW_MOVING" in slow_skus["SKU-10"]["flags"]


def test_07_stock_count_discrepancies(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_stock_count_discrepancies.invoke({})
    assert res["discrepancy_count"] == 2
    by_id = {c["count_id"]: c for c in res["discrepancies"]}
    assert by_id["CNT-001"]["variance"] == -3
    assert by_id["CNT-001"]["variance_pct"] == 20.0
    assert by_id["CNT-001"]["recount_recommended"] is True
    assert by_id["CNT-001"]["verified"] is True
    assert by_id["CNT-002"]["variance"] == -3
    assert by_id["CNT-002"]["recount_recommended"] is True
    assert by_id["CNT-002"]["verified"] is False


def test_08_picking_efficiency_and_accuracy(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_picking_efficiency.invoke({})
    assert res["total_picks"] == 14  # 14-day window (inclusive)
    assert res["total_labour_hours"] > 0
    assert res["units_per_labour_hour"] > 0
    assert 95.0 < res["pick_accuracy_pct"] < 100.0
    assert res["exact_order_accuracy_pct"] < 100.0
    assert len(res["operator_breakdown"]) >= 2


def test_09_shift_workload_balance(seeded_insights_db: tuple[Path, Path]) -> None:
    res = get_shift_workload_balance.invoke({})
    assert set(res["flagged_shifts"]) == {"EVENING"}
    assert res["productive_shift_hours"] == 7.0
    assert res["estimated_open_task_hours"] >= 0.75
    by_shift = {s["shift_name"]: s for s in res["shifts"]}
    assert by_shift["MORNING"]["balance_status"] == "BALANCED"
    assert "OVERLOADED" in by_shift["EVENING"]["balance_status"]


def test_10_daily_priorities_and_audit_logs(seeded_insights_db: tuple[Path, Path]) -> None:
    db_path, _ = seeded_insights_db
    res = get_daily_priorities.invoke({})
    assert res["priority_count"] >= 9
    categories = [p["category"] for p in res["priorities"]]
    assert categories[0] == "OVERDUE_INBOUND"
    assert "EXPIRED_STOCK" in categories
    assert "BLOCKED_ZONE" in categories
    assert "AT_RISK_OUTBOUND" in categories
    assert "LOW_OR_OOS_STOCK" in categories
    assert "SHIFT_IMBALANCE" in categories
    assert len(res["proactive_suggestions"]) >= 1

    with get_db_connection(db_path) as conn:
        audit_count = conn.execute(
            "SELECT COUNT(*) FROM audit_logs WHERE decision = 'AUTO_READ' AND tool_name = 'get_daily_priorities';"
        ).fetchone()[0]
    assert audit_count == 1


def test_lookup_staff_records_and_skus(seeded_insights_db: tuple[Path, Path]) -> None:
    staff_res = list_warehouse_staff.invoke({})
    assert staff_res["staff_count"] == 8
    assert any(s["name"] == "Ravi Kumar" and s["availability"] == "AVAILABLE" for s in staff_res["staff"])

    rec_res = lookup_persisted_records_and_audit.invoke({"reference_id": "TASK-000"})
    assert rec_res["found"] is True
    assert rec_res["record"]["owner_name"] == "Meera Nair"
    assert rec_res["record"]["due_date"] == "2026-12-08"

    inv_res = list_skus_and_bins.invoke({})
    assert inv_res["skus_count"] == 20
    assert len(inv_res["bins"]) == 26

    det_res = list_orders_batches_and_logs.invoke({})
    assert len(det_res["purchase_orders"]) == 17
    assert len(det_res["inventory_batches"]) >= 20
    assert len(det_res["stock_counts"]) == 2
    assert len(det_res["pick_logs"]) >= 14


class MultiInsightStubLLM(BaseChatModel):
    """Stub LLM routing each prompt to the matching insight tool."""

    @property
    def _llm_type(self) -> str:
        return "multi-insight-stub"

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None, **kwargs: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content="stub"))])

    def with_structured_output(self, schema: Any, **kwargs: Any):
        def _route(messages: list[BaseMessage]) -> CoordinatorResponse:
            real_msgs = [
                m
                for m in messages
                if not (isinstance(m, HumanMessage) and str(m.content).startswith("Review the conversation"))
            ]
            last_msg = real_msgs[-1]
            if isinstance(last_msg, AIMessage) and str(last_msg.content).startswith("INSIGHT_OK:"):
                return CoordinatorResponse(next_agent="end", final_answer=True, answer=str(last_msg.content))
            return CoordinatorResponse(
                next_agent="insights_agent",
                plan=[{"agent": "insights_agent", "task": "Answer warehouse insight query"}],
                final_answer=False,
            )

        return RunnableLambda(_route)

    def bind_tools(self, tools: Any, **kwargs: Any):
        def _respond(messages: list[BaseMessage]) -> AIMessage:
            last_msg = messages[-1]
            if isinstance(last_msg, ToolMessage):
                return AIMessage(content=f"INSIGHT_OK: {str(last_msg.content)[:180]}")

            query = str(next(m.content for m in reversed(messages) if isinstance(m, HumanMessage))).lower()
            mapping = [
                ("inbound", "get_inbound_deliveries_status"),
                ("yesterday", "get_yesterday_volume_variance"),
                ("risk", "get_at_risk_outbound_orders"),
                ("zone", "get_zone_capacity_utilization"),
                ("expir", "get_ageing_and_expiring_stock"),
                ("discrepanc", "get_stock_count_discrepancies"),
                ("efficienc", "get_picking_efficiency"),
                ("shift", "get_shift_workload_balance"),
                ("first", "get_daily_priorities"),
            ]
            selected = "get_low_or_oos_skus"
            for kw, tool_name in mapping:
                if kw in query:
                    selected = tool_name
                    break
            return AIMessage(content="", tool_calls=[{"id": f"call_{selected}", "name": selected, "args": {}}])

        return RunnableLambda(_respond)


def test_graph_routes_all_10_insights(seeded_insights_db: tuple[Path, Path]) -> None:
    _, cp_path = seeded_insights_db
    graph = WarehouseCopilotGraph(llm=MultiInsightStubLLM(), checkpoint_db_path=cp_path)
    prompts = [
        "How many inbound deliveries are due today?",
        "How did yesterday compare with plan?",
        "Which outbound orders are at risk?",
        "Which SKUs are low on stock?",
        "Which storage zones are nearly full?",
        "Which stock is nearing expiry?",
        "Which SKUs have count discrepancies?",
        "How efficient is picking?",
        "Are any shifts understaffed or overloaded?",
        "What should I address first today?",
    ]
    try:
        for i, prompt in enumerate(prompts, start=1):
            out = graph.chat(f"ins-thread-{i}", prompt)
            assert out["status"] == "completed"
            assert out["answer"].startswith("INSIGHT_OK:")
            assert out["pending_approval"] is None
    finally:
        graph.close()
