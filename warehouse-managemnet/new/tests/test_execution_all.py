"""Comprehensive deterministic tests for all 20 execution actions (11-30) and safety gates."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda

from apps.agents.graph import WarehouseCopilotGraph
from apps.agents.models.schemas import CoordinatorResponse
from apps.agents.tools.execution_registry import ALL_EXECUTION_TOOLS
from apps.agents.tools.guardrails import ToolExecutionError
from apps.agents.tools.inbound_tools import (
    assign_unloading_task_tool,
    create_qc_task_tool,
    record_gr_discrepancy_tool,
    schedule_inbound_dock_tool,
)
from apps.agents.tools.inventory_tools import (
    assign_cycle_count_task_tool,
    assign_putaway_task_tool,
    create_replenishment_task_tool,
    create_stock_transfer_tool,
    raise_stock_adjustment_tool,
    request_quarantine_or_disposal_tool,
)
from apps.agents.tools.ops_desk_tools import (
    raise_maintenance_safety_ticket_tool,
    reassign_or_cover_shift_tool,
    send_daily_summary_tool,
    update_task_or_ticket_tool,
)
from apps.agents.tools.outbound_tools import (
    assign_packing_task_tool,
    create_picking_task_tool,
    create_return_inspection_tool,
    record_shipment_handover_tool,
    reprioritize_order_tool,
    schedule_dispatch_loading_tool,
)
from apps.helpers.config import get_settings
from apps.services.stores.sqlite_db.database import get_db_connection
from apps.services.stores.sqlite_db.seed import seed_database

REF_TODAY = date(2026, 12, 8)


@pytest.fixture()
def isolated_exec_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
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


def test_all_20_execution_tools_registered() -> None:
    assert len(ALL_EXECUTION_TOOLS) == 20


def test_11_to_14_inbound_actions_and_validations(isolated_exec_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_exec_db

    # 11: Schedule inbound dock + reject overlap
    r11 = schedule_inbound_dock_tool.invoke(
        {
            "delivery_id": "DEL-TODAY-1",
            "dock_id": "DOCK-IN-01",
            "slot_start": "2026-12-08T10:00:00",
            "slot_end": "2026-12-08T11:00:00",
        }
    )
    assert r11["reference_id"].startswith("APT-")
    assert r11["status"] == "SCHEDULED"

    with pytest.raises(ToolExecutionError, match="already has appointment"):
        schedule_inbound_dock_tool.invoke(
            {
                "delivery_id": "DEL-TODAY-2",
                "dock_id": "DOCK-IN-01",
                "slot_start": "2026-12-08T10:30:00",
                "slot_end": "2026-12-08T11:30:00",
            }
        )

    # D21: Rescheduling DEL-TODAY-1 atomically cancels old APT and creates a new one
    r11_resched = schedule_inbound_dock_tool.invoke(
        {
            "delivery_id": "DEL-TODAY-1",
            "dock_id": "DOCK-IN-02",
            "slot_start": "2026-12-08T12:00:00",
            "slot_end": "2026-12-08T13:00:00",
        }
    )
    assert r11_resched["rescheduled_from"] == r11["reference_id"]
    with get_db_connection(db_path) as conn:
        old_st = conn.execute(
            "SELECT status FROM dock_appointments WHERE appointment_id = ?;", (r11["reference_id"],)
        ).fetchone()[0]
        assert old_st == "CANCELLED"
    # 12: Assign unloading task (with description & due_date)
    r12 = assign_unloading_task_tool.invoke({"delivery_id": "DEL-TODAY-1", "owner": "Ravi"})
    assert r12["reference_id"].startswith("TASK-")
    assert r12["task_type"] == "UNLOAD_GR"
    assert r12["description"] != ""
    assert r12["due_date"] == "2026-12-08"

    # 13: Record GR discrepancy
    r13 = record_gr_discrepancy_tool.invoke(
        {"delivery_id": "DEL-TODAY-1", "sku_id": "SKU-01", "discrepancy_type": "DAMAGED", "qty": 3, "notes": "Wet box"}
    )
    assert r13["reference_id"].startswith("DSC-")
    assert r13["status"] == "RECORDED"

    # 14: Create QC task
    r14 = create_qc_task_tool.invoke({"batch_id": "BAT-001", "owner": "Meera"})
    assert r14["reference_id"].startswith("TASK-")
    assert r14["task_type"] == "QUALITY_INSPECTION"

    with get_db_connection(db_path) as conn:
        assert conn.execute("SELECT qc_status FROM inventory_batches WHERE batch_id = 'BAT-001';").fetchone()[0] == "PENDING_QC"
        assert conn.execute("SELECT has_discrepancy FROM bins WHERE bin_id = 'BIN-RCV-01';").fetchone()[0] == 1


def test_15_to_20_inventory_actions_and_wh02_transfer_scope(isolated_exec_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_exec_db

    # 15: Putaway (D3 Opt B: creates task OPEN; closing via ACT-29 moves physical stock)
    r15 = assign_putaway_task_tool.invoke(
        {"sku_id": "SKU-01", "qty": 10, "dest_bin_id": "BIN-PK-01", "owner": "Anita"}
    )
    assert r15["task_type"] == "PUTAWAY"
    update_task_or_ticket_tool.invoke({"ref_id": r15["reference_id"], "status": "CLOSED", "notes": "Putaway done"})

    # 16: Replenishment (D3 Opt B: close applies movement)
    r16 = create_replenishment_task_tool.invoke(
        {"sku_id": "SKU-02", "qty": 15, "source_bin_id": "BIN-RES-01", "dest_bin_id": "BIN-PK-02", "owner": "Ravi"}
    )
    assert r16["task_type"] == "REPLENISHMENT"
    update_task_or_ticket_tool.invoke({"ref_id": r16["reference_id"], "status": "CLOSED", "notes": "Replenished"})

    # 17: Cycle count
    r17 = assign_cycle_count_task_tool.invoke({"owner": "Meera", "zone": "Z-RES"})
    assert r17["task_type"] == "CYCLE_COUNT"

    # 18: Stock adjustment request (verified CNT-001 works; unverified CNT-002 rejected)
    with pytest.raises(ToolExecutionError, match="not verified"):
        raise_stock_adjustment_tool.invoke({"count_id": "CNT-002", "reason": "Test unverified"})

    r18 = raise_stock_adjustment_tool.invoke({"count_id": "CNT-001", "reason": "Verified physical recount"})
    assert r18["reference_id"].startswith("REQ-")
    assert r18["request_type"] == "ADJUSTMENT"
    assert r18["status"] == "SUBMITTED"

    # 19: Quarantine/disposal request (reserved qty protected: BAT-018 has 35 on_hand, 5 reserved = 30 unreserved)
    with pytest.raises(ToolExecutionError, match="exceeds unreserved available stock"):
        request_quarantine_or_disposal_tool.invoke(
            {"batch_id": "BAT-018", "action_type": "QUARANTINE", "qty": 35, "reason": "Exceeds unreserved"}
        )

    r19 = request_quarantine_or_disposal_tool.invoke(
        {"batch_id": "BAT-018", "action_type": "QUARANTINE", "qty": 10, "reason": "Near expiry hold"}
    )
    assert r19["request_type"] == "QUARANTINE"

    # 20: Stock transfer within WH-01 (bin-to-bin) AND to WH-02 allowed; sourcing from WH-02 blocked
    r20_wh1 = create_stock_transfer_tool.invoke(
        {
            "sku_id": "SKU-02",
            "qty": 10,
            "source_bin_id": "BIN-RES-01",
            "dest_warehouse_id": "WH-01",
            "dest_bin_id": "BIN-PK-02",
            "reason": "Internal WH-01 bin balancing",
        }
    )
    assert r20_wh1["request_type"] == "TRANSFER"
    assert r20_wh1["dest_warehouse_id"] == "WH-01"

    r20 = create_stock_transfer_tool.invoke(
        {
            "sku_id": "SKU-02",
            "qty": 20,
            "source_bin_id": "BIN-RES-01",
            "dest_warehouse_id": "WH-02",
            "dest_bin_id": "BIN-WH2-01",
            "reason": "Relieve Z-RES capacity",
        }
    )
    assert r20["request_type"] == "TRANSFER"
    assert r20["dest_warehouse_id"] == "WH-02"

    # D6: Bidirectional WH-02 -> WH-01 allowed; neither-end-in-WH-01 refused
    r20_in = create_stock_transfer_tool.invoke(
        {
            "sku_id": "SKU-04",
            "qty": 10,
            "source_warehouse_id": "WH-02",
            "source_bin_id": "BIN-WH2-01",
            "dest_warehouse_id": "WH-01",
            "dest_bin_id": "BIN-PK-04",
            "reason": "Pull overflow stock back to WH-01",
        }
    )
    assert r20_in["request_type"] == "TRANSFER"

    with pytest.raises(ToolExecutionError, match="at least one end in WH-01"):
        create_stock_transfer_tool.invoke(
            {
                "sku_id": "SKU-04",
                "qty": 5,
                "source_warehouse_id": "WH-02",
                "source_bin_id": "BIN-WH2-01",
                "dest_warehouse_id": "WH-02",
                "dest_bin_id": "BIN-WH2-02",
            }
        )

    with get_db_connection(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM stock_requests;").fetchone()[0] == 5
        bins_by_id = {
            r["bin_id"]: dict(r)
            for r in conn.execute("SELECT bin_id, occupied_units, has_discrepancy, has_quarantine FROM bins;").fetchall()
        }
        assert bins_by_id["BIN-RCV-01"]["occupied_units"] == 110
        assert bins_by_id["BIN-PK-01"]["occupied_units"] == 19
        assert bins_by_id["BIN-PK-01"]["has_discrepancy"] == 0
        assert bins_by_id["BIN-RES-01"]["occupied_units"] == 95
        assert bins_by_id["BIN-PK-02"]["occupied_units"] == 33
        assert bins_by_id["BIN-CLD-03"]["occupied_units"] == 30
        assert bins_by_id["BIN-QRN-01"]["occupied_units"] == 20
        assert bins_by_id["BIN-QRN-01"]["has_quarantine"] == 1
        assert bins_by_id["BIN-WH2-01"]["occupied_units"] == 100


def test_21_to_26_outbound_actions(isolated_exec_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_exec_db

    # 21: Picking task (ORD-RISK-1 has OOS SKU-05 -> fails; ORD-RISK-2 has stock -> succeeds)
    with pytest.raises(ToolExecutionError, match="Insufficient available stock"):
        create_picking_task_tool.invoke({"order_id": "ORD-RISK-1", "owner": "Vikram"})

    r21 = create_picking_task_tool.invoke({"order_id": "ORD-RISK-2", "owner": "Vikram"})
    assert r21["task_type"] == "PICKING"

    # 22: Reprioritize order
    r22 = reprioritize_order_tool.invoke({"order_id": "ORD-RISK-1", "priority": "URGENT", "reason": "VIP customer"})
    assert r22["priority"] == "URGENT"
    assert r22["status"] == "REPRIORITIZED"
    assert r22["order_status"] == "PENDING"

    # 23: Packing task
    r23 = assign_packing_task_tool.invoke({"order_id": "ORD-RISK-2", "owner": "Neha"})
    assert r23["task_type"] == "PACKING_VERIFICATION"

    # 24: Dispatch dock slot + loading task
    r24 = schedule_dispatch_loading_tool.invoke(
        {
            "order_id": "ORD-RISK-2",
            "dock_id": "DOCK-OUT-01",
            "slot_start": "2026-12-08T15:00:00",
            "slot_end": "2026-12-08T16:00:00",
            "owner": "Arjun",
        }
    )
    assert r24["reference_id"].startswith("APT-")
    assert r24["task_id"].startswith("TASK-")

    # 25: Record shipment handover
    r25 = record_shipment_handover_tool.invoke(
        {"order_id": "ORD-RISK-2", "carrier": "BlueDart Air", "handover_ref": "BD-99881"}
    )
    assert r25["reference_id"].startswith("SHP-")
    assert r25["status"] == "HANDED_OVER"

    # 26: Return inspection & restocking task
    r26 = create_return_inspection_tool.invoke(
        {"sku_id": "SKU-03", "qty": 4, "return_ref": "RET-501", "owner": "Meera"}
    )
    assert r26["task_type"] == "RETURN_INSPECTION_RESTOCK"

    with get_db_connection(db_path) as conn:
        assert conn.execute("SELECT status FROM outbound_orders WHERE order_id = 'ORD-RISK-2';").fetchone()[0] == "SHIPPED"
        assert conn.execute("SELECT occupied_units FROM bins WHERE bin_id = 'BIN-PK-03';").fetchone()[0] == 130


def test_27_to_30_ops_desk_and_summary(isolated_exec_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_exec_db

    # 27: D9 Staff checks — ON_LEAVE & missing skill blocked; overloaded gives warning only
    r27_warn = reassign_or_cover_shift_tool.invoke({"owner": "Vikram", "shift_id": "SHF-E2", "notes": "Overload warn"})
    assert "overload_warning" in r27_warn

    with pytest.raises(ToolExecutionError, match="lacks required skill"):
        assign_putaway_task_tool.invoke({"sku_id": "SKU-01", "qty": 5, "dest_bin_id": "BIN-PK-01", "owner": "Karan"})

    with get_db_connection(db_path) as conn:
        conn.execute("UPDATE staff SET availability = 'ON_LEAVE' WHERE staff_id = 'STF-02';")
    try:
        with pytest.raises(ToolExecutionError, match="not available"):
            reassign_or_cover_shift_tool.invoke({"owner": "Anita", "shift_id": "SHF-E2", "notes": "On leave check"})
    finally:
        with get_db_connection(db_path) as conn:
            conn.execute("UPDATE staff SET availability = 'AVAILABLE' WHERE staff_id = 'STF-02';")

    r27 = reassign_or_cover_shift_tool.invoke({"owner": "Neha", "shift_id": "SHF-E1", "notes": "Cover peak evening"})
    assert r27["reference_id"].startswith("TASK-")
    assert r27["action"] == "SHIFT_COVERAGE_ASSIGNED"

    r27_by_name = reassign_or_cover_shift_tool.invoke({"owner": "Ravi", "shift_id": "EVENING", "notes": "Cover evening shift"})
    assert r27_by_name["shift_id"] in {"SHF-E1", "SHF-E2"}
    assert r27_by_name["action"] == "SHIFT_COVERAGE_ASSIGNED"

    # 28: Maintenance/safety ticket with due_date
    r28 = raise_maintenance_safety_ticket_tool.invoke(
        {
            "category": "SAFETY",
            "zone_or_equipment": "Z-COLD / Forklift-2",
            "description": "Wet floor near cold dock",
            "priority": "URGENT",
            "owner": "Karan",
            "due_date": "2026-12-09",
        }
    )
    assert r28["reference_id"].startswith("TKT-")
    assert r28["status"] == "OPEN"
    assert r28["due_date"] == "2026-12-09"

    # 29: Update / escalate / close existing task or ticket preserving ticket description & updating notes column
    r29 = update_task_or_ticket_tool.invoke(
        {
            "ref_id": r28["reference_id"],
            "status": "ESCALATED",
            "notes": "Needs safety sign-off",
            "owner": "Priya",
            "due_date": "2026-12-10",
        }
    )
    assert r29["status"] == "ESCALATED"
    assert r29["due_date"] == "2026-12-10"
    assert r29["notes"] == "Needs safety sign-off"
    with get_db_connection(db_path) as conn:
        tk_row = conn.execute(
            "SELECT description, notes, due_date, updated_at FROM tickets WHERE ticket_id = ?;",
            (r28["reference_id"],),
        ).fetchone()
        assert tk_row["description"] == "Wet floor near cold dock"
        assert tk_row["notes"] == "Needs safety sign-off"
        assert tk_row["due_date"] == "2026-12-10"
        assert tk_row["updated_at"] != ""
        assert conn.execute("SELECT is_blocked FROM zones WHERE zone_id = 'Z-COLD';").fetchone()[0] == 1

    with pytest.raises(ToolExecutionError, match="currently blocked"):
        assign_putaway_task_tool.invoke(
            {"sku_id": "SKU-06", "qty": 5, "dest_bin_id": "BIN-CLD-01", "owner": "Anita"}
        )

    r29_close = update_task_or_ticket_tool.invoke(
        {
            "ref_id": r28["reference_id"],
            "status": "CLOSED",
            "notes": "Floor dried and verified safe",
            "owner": "Karan",
        }
    )
    assert r29_close["status"] == "CLOSED"
    with get_db_connection(db_path) as conn:
        assert conn.execute("SELECT is_blocked FROM zones WHERE zone_id = 'Z-COLD';").fetchone()[0] == 0

    # 30: Send mock daily summary
    r30 = send_daily_summary_tool.invoke({"recipient": "Operations Manager"})
    assert r30["reference_id"].startswith("NTF-")
    assert r30["status"] == "SENT"
    assert r30["metrics"]["inbound_overdue"] == 1

    with get_db_connection(db_path) as conn:
        notifs = conn.execute("SELECT recipient FROM notifications;").fetchall()
        recipients = {n[0] for n in notifs}
        assert {"Karan Singh", "Warehouse Supervisor", "Operations Manager"}.issubset(recipients)


def test_hitl_universal_gate_reject_duplicate_and_tool_failure(
    isolated_exec_db: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path, cp_path = isolated_exec_db

    class TicketStubLLM(BaseChatModel):
        @property
        def _llm_type(self) -> str:
            return "ticket-stub"

        def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None, **kwargs: Any) -> ChatResult:
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content="stub"))])

        def with_structured_output(self, schema: Any, **kwargs: Any):
            return RunnableLambda(
                lambda msgs: CoordinatorResponse(
                    next_agent="execution_agent",
                    plan=[{"agent": "execution_agent", "task": "Raise ticket"}],
                    final_answer=False,
                )
            )

        def bind_tools(self, tools: Any, **kwargs: Any):
            def _resp(msgs: list[BaseMessage]) -> AIMessage:
                last = msgs[-1]
                if isinstance(last, ToolMessage):
                    return AIMessage(content=f"RESULT: {last.content}")
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "call_tkt_1",
                            "name": "raise_maintenance_safety_ticket_tool",
                            "args": {
                                "category": "MAINTENANCE",
                                "zone_or_equipment": "DOCK-IN-01",
                                "description": "Dock leveler hydraulic leak",
                                "priority": "HIGH",
                                "owner": "Karan",
                            },
                        }
                    ],
                )

            return RunnableLambda(_resp)

    graph = WarehouseCopilotGraph(llm=TicketStubLLM(), checkpoint_db_path=cp_path)
    try:
        # 1. Pauses at HITL for non-replenishment tool (proves universal HITL across 11-30)
        res = graph.chat("tkt-thread-1", "Raise maintenance ticket for DOCK-IN-01")
        assert res["status"] == "awaiting_approval"
        assert "DOCK-IN-01" in res["pending_approval"]["summary"]

        # 2. Reject leaves tickets unchanged
        rej = graph.resume_hitl("tkt-thread-1", approved=False)
        assert "unchanged" in rej["answer"].lower()
        with get_db_connection(db_path) as conn:
            assert conn.execute("SELECT COUNT(*) FROM tickets;").fetchone()[0] == 0

        # 3. Simulated tool failure on Approve never claims success
        monkeypatch.setenv("SIMULATE_TOOL_FAILURE", "true")
        get_settings.cache_clear()
        res_fail = graph.chat("tkt-thread-2", "Raise maintenance ticket for DOCK-IN-01")
        assert res_fail["status"] == "awaiting_approval"
        app_fail = graph.resume_hitl("tkt-thread-2", approved=True)
        payload_err = json.loads(app_fail["answer"].replace("RESULT: ", ""))
        assert payload_err["status"] == "ERROR"
        assert payload_err["persisted"] is False
        with get_db_connection(db_path) as conn:
            assert conn.execute("SELECT COUNT(*) FROM tickets;").fetchone()[0] == 0

        # 4. Normal Approve persists TKT-xxx
        monkeypatch.setenv("SIMULATE_TOOL_FAILURE", "false")
        get_settings.cache_clear()
        res_ok = graph.chat("tkt-thread-3", "Raise maintenance ticket for DOCK-IN-01")
        app_ok = graph.resume_hitl("tkt-thread-3", approved=True)
        payload_ok = json.loads(app_ok["answer"].replace("RESULT: ", ""))
        assert payload_ok["reference_id"].startswith("TKT-")
        assert payload_ok["status"] == "OPEN"
    finally:
        graph.close()


def test_audit_summary_endpoint(isolated_exec_db: tuple[Path, Path]) -> None:
    from apps.api.app import app

    send_daily_summary_tool.invoke({"recipient": "Operations Manager"})
    client = TestClient(app)
    res = client.get("/audit/summary")
    assert res.status_code == 200
    data = res.json()
    assert len(data["notifications"]) == 1
    assert "tasks" in data
    assert "audit_logs" in data
    assert "shipments" in data
    assert "gr_discrepancies" in data

    wh_res = client.get("/audit/warehouse")
    assert wh_res.status_code == 200
    wh = wh_res.json()
    assert wh["warehouse_id"] == "WH-01"
    assert len(wh["skus"]) == 20
    assert len(wh["staff"]) == 8
    assert len(wh["purchase_orders"]) >= 17
    assert len(wh["inventory_batches"]) >= 20
    assert len(wh["stock_counts"]) == 2
    assert len(wh["pick_logs"]) >= 14
    assert len(wh["daily_volume_targets"]) == 16
    assert wh["staff"][0]["availability"] == "AVAILABLE"

    reset_res = client.post("/audit/reset-seed")
    assert reset_res.status_code == 200
    assert reset_res.json()["status"] == "reset"


def test_coordinator_combines_insights_and_execution_in_one_request(
    isolated_exec_db: tuple[Path, Path],
) -> None:
    """Verify compound Insights + Execution flow routes both specialists and combines results via Coordinator."""
    db_path, cp_path = isolated_exec_db

    class CompoundStubLLM(BaseChatModel):
        @property
        def _llm_type(self) -> str:
            return "compound-stub"

        def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None, **kwargs: Any) -> ChatResult:
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content="stub"))])

        def with_structured_output(self, schema: Any, **kwargs: Any):
            def _route(messages: list[BaseMessage]) -> CoordinatorResponse:
                texts = [str(m.content) for m in messages]
                has_insight = any("INSIGHT_DONE:" in t for t in texts)
                has_exec = any("EXEC_DONE:" in t for t in texts)
                plan = [
                    {"agent": "insights_agent", "task": "Check low picking bins"},
                    {"agent": "execution_agent", "task": "Replenish SKU-02"},
                ]
                if not has_insight:
                    return CoordinatorResponse(next_agent="insights_agent", plan=plan, final_answer=False)
                if not has_exec:
                    return CoordinatorResponse(next_agent="execution_agent", plan=plan, final_answer=False)
                insight_line = next(t for t in texts if "INSIGHT_DONE:" in t)
                exec_line = next(t for t in texts if "EXEC_DONE:" in t)
                return CoordinatorResponse(
                    next_agent="end",
                    plan=plan,
                    final_answer=True,
                    answer=f"COMBINED | {insight_line} | {exec_line}",
                )

            return RunnableLambda(_route)

        def bind_tools(self, tools: Any, **kwargs: Any):
            tool_names = {t.name for t in tools}

            def _resp(messages: list[BaseMessage]) -> AIMessage:
                last = messages[-1]
                if "get_low_or_oos_skus" in tool_names:
                    if isinstance(last, ToolMessage):
                        data = json.loads(str(last.content))
                        return AIMessage(content=f"INSIGHT_DONE: {data['low_picking_bins_count']} low picking bins")
                    return AIMessage(
                        content="",
                        tool_calls=[{"id": "call_c_ins", "name": "get_low_or_oos_skus", "args": {}}],
                    )
                if "create_replenishment_task_tool" in tool_names:
                    if isinstance(last, ToolMessage):
                        data = json.loads(str(last.content))
                        return AIMessage(content=f"EXEC_DONE: {data['reference_id']} ({data['status']})")
                    return AIMessage(
                        content="",
                        tool_calls=[
                            {
                                "id": "call_c_exe",
                                "name": "create_replenishment_task_tool",
                                "args": {
                                    "sku_id": "SKU-02",
                                    "qty": 15,
                                    "source_bin_id": "BIN-RES-01",
                                    "dest_bin_id": "BIN-PK-02",
                                    "owner": "Ravi",
                                },
                            }
                        ],
                    )
                return AIMessage(content="unused")

            return RunnableLambda(_resp)

    graph = WarehouseCopilotGraph(llm=CompoundStubLLM(), checkpoint_db_path=cp_path)
    try:
        res1 = graph.chat("compound-1", "Check low bins and replenish 15 units of SKU-02 for Ravi")
        assert res1["status"] == "awaiting_approval"

        res2 = graph.resume_hitl("compound-1", approved=True)
        assert res2["status"] == "completed"
        assert "COMBINED |" in res2["answer"]
        assert "INSIGHT_DONE:" in res2["answer"]
        assert "EXEC_DONE: TASK-" in res2["answer"]

        with get_db_connection(db_path) as conn:
            assert conn.execute("SELECT COUNT(*) FROM tasks WHERE task_type = 'REPLENISHMENT';").fetchone()[0] == 1
    finally:
        graph.close()
