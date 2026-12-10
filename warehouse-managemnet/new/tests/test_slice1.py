"""Offline deterministic tests for Slice 1 (seed, Activity 04, Activity 16, guardrails, and HITL graph)."""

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
from apps.agents.tools.guardrails import ToolExecutionError, execute_guarded_write
from apps.helpers.config import get_settings
from apps.services.mock_systems.wms import create_replenishment_task, query_low_or_oos_skus
from apps.services.stores.sqlite_db.database import get_db_connection
from apps.services.stores.sqlite_db.seed import seed_database


@pytest.fixture()
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """Create an isolated seeded SQLite DB + checkpoint DB per test."""
    db_path = tmp_path / "warehouse.db"
    cp_path = tmp_path / "checkpoints.db"
    monkeypatch.setenv("DB_PATH", str(db_path))
    monkeypatch.setenv("CHECKPOINT_DB_PATH", str(cp_path))
    monkeypatch.setenv("DEMO_TODAY", "2026-12-08")
    monkeypatch.setenv("SIMULATE_TOOL_FAILURE", "false")
    get_settings.cache_clear()

    seed_database(db_path=db_path, reference_today=date(2026, 12, 8))
    yield db_path, cp_path
    get_settings.cache_clear()


class StubCopilotLLM(BaseChatModel):
    """Deterministic stub chat model driving Coordinator, Insights, and Execution in offline tests."""

    mode: str = "base"

    @property
    def _llm_type(self) -> str:
        return "stub-copilot"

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
            if isinstance(last_msg, AIMessage) and any(
                k in str(last_msg.content) for k in ("SKU-02", "SKU-05", "TASK-", "rejected")
            ):
                return CoordinatorResponse(next_agent="end", final_answer=True, answer=str(last_msg.content))

            last_human = next((str(m.content) for m in reversed(real_msgs) if isinstance(m, HumanMessage)), "").lower()
            if "low" in last_human or "which" in last_human:
                return CoordinatorResponse(
                    next_agent="insights_agent",
                    plan=[{"agent": "insights_agent", "task": "Check low picking bins"}],
                    final_answer=False,
                )
            return CoordinatorResponse(
                next_agent="execution_agent",
                plan=[{"agent": "execution_agent", "task": "Prepare replenishment task"}],
                final_answer=False,
            )

        return RunnableLambda(_route)

    def bind_tools(self, tools: Any, **kwargs: Any):
        tool_names = {t.name for t in tools}

        def _respond(messages: list[BaseMessage]) -> AIMessage:
            last_msg = messages[-1]
            if "get_low_or_oos_skus" in tool_names:
                if isinstance(last_msg, ToolMessage):
                    data = json.loads(str(last_msg.content))
                    return AIMessage(
                        content=f"Found {data['low_or_oos_count']} low/OOS SKUs and {data['low_picking_bins_count']} low picking bins (SKU-01, SKU-02)."
                    )
                return AIMessage(
                    content="",
                    tool_calls=[{"id": "call_ins_1", "name": "get_low_or_oos_skus", "args": {}}],
                )

            if "create_replenishment_task_tool" in tool_names:
                if isinstance(last_msg, ToolMessage):
                    payload = json.loads(str(last_msg.content))
                    if payload.get("status") == "ERROR":
                        return AIMessage(content=f"Action failed: {payload['error']}")
                    return AIMessage(
                        content=f"Created replenishment task {payload['reference_id']} (status: {payload['status']})."
                    )
                last_human = next((str(m.content) for m in reversed(messages) if isinstance(m, HumanMessage)), "")
                if "BIN-RES-01" not in last_human:
                    return AIMessage(
                        content="Please specify quantity, source reserve bin, and destination picking bin."
                    )
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "call_exe_1",
                            "name": "create_replenishment_task_tool",
                            "args": {
                                "sku_id": "SKU-02",
                                "qty": 20,
                                "source_bin_id": "BIN-RES-01",
                                "dest_bin_id": "BIN-PK-02",
                                "owner": "Ravi",
                                "notes": "Urgent picking bin top-up",
                            },
                        }
                    ],
                )

            return AIMessage(content="No matching tools.")

        return RunnableLambda(_respond)


def test_seed_data_invariants(isolated_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_db
    with get_db_connection(db_path) as conn:
        sku_count = conn.execute("SELECT COUNT(*) FROM skus;").fetchone()[0]
        staff_count = conn.execute("SELECT COUNT(*) FROM staff;").fetchone()[0]
        wh_count = conn.execute("SELECT COUNT(*) FROM warehouses;").fetchone()[0]
        targets_count = conn.execute("SELECT COUNT(*) FROM daily_volume_targets;").fetchone()[0]
        zone_rows = conn.execute("SELECT * FROM zones WHERE warehouse_id = 'WH-01';").fetchall()
        bin_rows = conn.execute("SELECT * FROM bins WHERE warehouse_id = 'WH-01';").fetchall()
        dock_rows = conn.execute("SELECT * FROM docks WHERE warehouse_id = 'WH-01';").fetchall()

    assert sku_count == 20
    assert staff_count == 8
    assert wh_count == 2
    assert targets_count == 16
    assert len(zone_rows) == 8
    assert any(z["zone_id"] == "Z-HAZ" and z["is_blocked"] == 1 for z in zone_rows)
    assert len(bin_rows) == 25
    assert len(dock_rows) == 4
    assert {b["bin_id"] for b in bin_rows if b["has_discrepancy"] == 1} == {"BIN-PK-01", "BIN-PK-08"}
    assert {b["bin_id"] for b in bin_rows if b["has_quarantine"] == 1} == {"BIN-QRN-01"}

    # D12: 1 SKU per bin invariant
    with get_db_connection(db_path) as conn:
        multi_sku = conn.execute(
            "SELECT bin_id, COUNT(DISTINCT sku_id) AS cnt FROM inventory_batches GROUP BY bin_id HAVING cnt > 1;"
        ).fetchall()
    assert len(multi_sku) == 0

    # Ensure WH-01 bins + docks occupy non-overlapping 2D floor cells
    occupied_cells: set[tuple[int, int]] = set()
    for item in [*bin_rows, *dock_rows]:
        assert item["width"] >= 1 and item["height"] >= 1
        for dx in range(item["width"]):
            for dy in range(item["height"]):
                cell = (item["x"] + dx, item["y"] + dy)
                assert cell not in occupied_cells, f"Overlapping 2D cell {cell}"
                occupied_cells.add(cell)


def test_activity_04_deterministic_low_and_oos(isolated_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_db
    with get_db_connection(db_path) as conn:
        result = query_low_or_oos_skus(conn, managed_warehouse_id="WH-01")

    by_sku = {item["sku_id"]: item for item in result["low_or_oos_skus"]}
    assert by_sku["SKU-05"]["status"] == "OUT_OF_STOCK"
    assert by_sku["SKU-05"]["available_qty"] == 0
    assert by_sku["SKU-01"]["status"] == "BELOW_MINIMUM"
    assert by_sku["SKU-18"]["status"] == "BELOW_MINIMUM"

    low_bins = {b["bin_id"]: b for b in result["low_picking_bins"]}
    assert "BIN-PK-01" in low_bins
    assert "BIN-PK-02" in low_bins
    assert low_bins["BIN-PK-02"]["reserve_sources"][0]["reserve_bin_id"] == "BIN-RES-01"


def test_activity_16_validation_and_wh01_scope(isolated_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_db
    with get_db_connection(db_path) as conn:
        with pytest.raises(ValueError, match="outside managed warehouse"):
            create_replenishment_task(
                conn,
                sku_id="SKU-04",
                qty=10,
                source_bin_id="BIN-WH2-01",
                dest_bin_id="BIN-PK-04",
                owner="Ravi",
            )
        with pytest.raises(ValueError, match="Insufficient unreserved stock"):
            create_replenishment_task(
                conn,
                sku_id="SKU-01",
                qty=50,
                source_bin_id="BIN-RES-01",
                dest_bin_id="BIN-PK-01",
                owner="Ravi",
            )
        with pytest.raises(ValueError, match="free capacity"):
            create_replenishment_task(
                conn,
                sku_id="SKU-02",
                qty=95,
                source_bin_id="BIN-RES-01",
                dest_bin_id="BIN-PK-02",
                owner="Ravi",
            )


def test_guardrails_idempotency_and_simulated_failure(isolated_db: tuple[Path, Path]) -> None:
    db_path, _ = isolated_db
    payload = {"sku_id": "SKU-02", "qty": 15, "source_bin_id": "BIN-RES-01", "dest_bin_id": "BIN-PK-02", "owner": "Ravi"}

    # Failure simulation must fail cleanly without inserting a task
    with pytest.raises(ToolExecutionError, match="Mock system error"):
        execute_guarded_write(
            tool_name="create_replenishment_task_tool",
            agent_name="execution_agent",
            idempotency_key="idem-fail-1",
            payload=payload,
            db_path=db_path,
            simulate_failure=True,
            fn=lambda conn: create_replenishment_task(conn, **payload),
        )

    # Normal write + duplicate idempotency replay must create only 1 row
    first = execute_guarded_write(
        tool_name="create_replenishment_task_tool",
        agent_name="execution_agent",
        idempotency_key="idem-ok-1",
        payload=payload,
        db_path=db_path,
        simulate_failure=False,
        fn=lambda conn: create_replenishment_task(conn, **payload),
    )
    second = execute_guarded_write(
        tool_name="create_replenishment_task_tool",
        agent_name="execution_agent",
        idempotency_key="idem-ok-1",
        payload=payload,
        db_path=db_path,
        simulate_failure=False,
        fn=lambda conn: create_replenishment_task(conn, **payload),
    )

    assert first["reference_id"] == second["reference_id"]
    assert first["idempotent_replay"] is False
    assert second["idempotent_replay"] is True

    with get_db_connection(db_path) as conn:
        replen_count = conn.execute("SELECT COUNT(*) FROM tasks WHERE task_type = 'REPLENISHMENT';").fetchone()[0]
    assert replen_count == 1


def test_full_graph_insight_missing_reject_and_approve(isolated_db: tuple[Path, Path]) -> None:
    db_path, cp_path = isolated_db
    graph = WarehouseCopilotGraph(llm=StubCopilotLLM(), checkpoint_db_path=cp_path)
    try:
        # 1. Read-only Insight (04)
        res1 = graph.chat("thread-1", "Which picking bins are low on stock?")
        assert res1["status"] == "completed"
        assert "SKU-02" in res1["answer"]

        # 2. Missing action details -> clarifying question, no DB write
        res2 = graph.chat("thread-1", "Assign replenishment to Ravi")
        assert res2["status"] == "completed"
        assert "specify" in res2["answer"].lower()

        # 3. Complete details -> pauses at HITL Gate; Reject must leave tasks and bins unchanged
        res3 = graph.chat("thread-1", "Move 20 from BIN-RES-01 to BIN-PK-02 for SKU-02, assign to Ravi")
        assert res3["status"] == "awaiting_approval"
        assert res3["pending_approval"]["activity_id"] == "16"
        assert res3["pending_approval"]["activity_label"] == "Stock Replenishment"
        assert res3["pending_approval"]["warning_note"] == "Awaiting approval. System state remains unchanged."
        assert res3["pending_approval"]["highlighted_bins"] == ["BIN-RES-01", "BIN-PK-02"]
        assert len(res3["pending_approval"]["impact_summary"]) >= 1
        assert res3["pending_approval"]["details"]["owner_staff_id"] == "STF-01"

        rej = graph.resume_hitl("thread-1", approved=False)
        assert rej["status"] == "completed"
        assert "unchanged" in rej["answer"].lower()

        with get_db_connection(db_path) as conn:
            assert conn.execute("SELECT COUNT(*) FROM tasks WHERE task_type = 'REPLENISHMENT';").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM audit_logs WHERE decision = 'REJECTED';").fetchone()[0] == 1
            assert conn.execute("SELECT occupied_units FROM bins WHERE bin_id = 'BIN-PK-02';").fetchone()[0] == 8

        # 4. Re-propose after sanitized rejection -> Approve -> persists TASK-xxx (D3 Opt B: bins unchanged until CLOSED)
        res4 = graph.chat("thread-1", "Move 20 from BIN-RES-01 to BIN-PK-02 for SKU-02, assign to Ravi")
        assert res4["status"] == "awaiting_approval"

        app = graph.resume_hitl("thread-1", approved=True)
        assert app["status"] == "completed"
        assert "TASK-" in app["answer"]

        with get_db_connection(db_path) as conn:
            assert conn.execute("SELECT COUNT(*) FROM tasks WHERE task_type = 'REPLENISHMENT';").fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM audit_logs WHERE decision = 'APPROVED';").fetchone()[0] == 1
            assert conn.execute("SELECT occupied_units FROM bins WHERE bin_id = 'BIN-RES-01';").fetchone()[0] == 120
            assert conn.execute("SELECT occupied_units FROM bins WHERE bin_id = 'BIN-PK-02';").fetchone()[0] == 8
    finally:
        graph.close()


def test_fastapi_endpoints_and_audit_routes(isolated_db: tuple[Path, Path]) -> None:
    from apps.api.app import app
    from apps.api.dependencies.dependencies import AppDependencies, get_app_dependencies

    _, cp_path = isolated_db
    stub_graph = WarehouseCopilotGraph(llm=StubCopilotLLM(), checkpoint_db_path=cp_path)
    app.dependency_overrides[get_app_dependencies] = lambda: AppDependencies(graph=stub_graph)
    try:
        client = TestClient(app)
        assert client.get("/health").json() == {"status": "ok"}

        chat_res = client.post(
            "/agent/chat",
            json={
                "thread_id": "api-thread-1",
                "message": "Move 20 from BIN-RES-01 to BIN-PK-02 for SKU-02, assign to Ravi",
            },
        )
        assert chat_res.status_code == 200
        body = chat_res.json()
        assert body["status"] == "awaiting_approval"

        hitl_res = client.post(
            "/hitl",
            json={"thread_id": "api-thread-1", "approved": True},
        )
        assert hitl_res.status_code == 200
        assert "TASK-" in hitl_res.json()["answer"]

        tasks = client.get("/audit/tasks").json()
        logs = client.get("/audit/logs").json()
        wh = client.get("/audit/warehouse").json()
        assert any(t["task_type"] == "REPLENISHMENT" for t in tasks)
        assert any(l["decision"] == "APPROVED" for l in logs)
        assert len(wh["zones"]) == 8
        assert len(wh["docks"]) == 4
        assert "BIN-PK-02" in wh["bin_skus"]

        # D4 + Direct UI Task Update Endpoint (zero LLM calls)
        prop = client.post(
            "/hitl/propose-task-update",
            json={
                "thread_id": "ui-direct-1",
                "ref_id": "TASK-000",
                "status": "CLOSED",
                "notes": "Verified on floor",
            },
        )
        assert prop.status_code == 200
        p_body = prop.json()
        assert p_body["status"] == "awaiting_approval"
        p_hash = p_body["pending_approval"]["payload_hash"]
        assert len(p_hash) == 64

        exec_res = client.post(
            "/hitl",
            json={"thread_id": "ui-direct-1", "approved": True, "payload_hash": p_hash},
        )
        assert exec_res.status_code == 200
        assert exec_res.json()["status"] == "completed"
        assert "CLOSED" in exec_res.json()["answer"]

        # D4: Stale state refusal if zone is blocked while awaiting approval
        chat_stale = client.post(
            "/agent/chat",
            json={
                "thread_id": "stale-thread-1",
                "message": "Move 20 from BIN-RES-01 to BIN-PK-02 for SKU-02, assign to Ravi",
            },
        ).json()
        assert chat_stale["status"] == "awaiting_approval"
        with get_db_connection(isolated_db[0]) as conn:
            conn.execute("UPDATE zones SET is_blocked = 1 WHERE zone_id = 'Z-RES';")
        stale_resp = client.post("/hitl", json={"thread_id": "stale-thread-1", "approved": True})
        assert stale_resp.status_code == 200, stale_resp.text
        stale_hitl = stale_resp.json()
        assert "refused" in stale_hitl["answer"].lower()
    finally:
        app.dependency_overrides.clear()
        stub_graph.close()
