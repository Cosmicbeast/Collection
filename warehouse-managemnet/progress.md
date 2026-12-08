# Warehouse Manager Copilot — Project Progress

**Last Updated**: 2026-12-08  
**Current Milestone**: **Slice 1 Complete & Verified** (End-to-End Core Loop)

---

## 1. Completed Milestones

- [x] **Blueprint & Architecture Locked**
  - [docs/AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md)
  - [docs/STRUCTURE.md](docs/STRUCTURE.md)
  - [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md)
  - [study.md](study.md) (plain-English "what is doing what" reference)
- [x] **Environment & Packaging**
  - Python `3.12.10` virtual environment created with `uv sync` (`89` packages installed, `pyproject.toml`, `uv.lock`, `.env.example`, `.gitignore`).
- [x] **Database Schema & 16-Day Synthetic Dataset**
  - Full 22-table SQLite schema (`apps/services/stores/sqlite_db/schema.sql`) and seeded `data/warehouse.db`:
    - `2` warehouses (`WH-01` managed, `WH-02` transfer partner)
    - `11` bins, `4` docks, `20` SKUs, `8` staff, `16` days of activity relative to `DEMO_TODAY`
- [x] **Safety Guardrails & Universal HITL Gate**
  - `WH-01` warehouse scope checks, reserve stock & bin free-capacity validation, `idempotency_keys` duplicate prevention, `SIMULATE_TOOL_FAILURE` test hook, `audit_logs` tracking, and `interrupt()`/`Command` HITL gate with message sanitization on rejection.
- [x] **Slice 1 Activities Implemented**
  - **Insight `04`**: Out-of-stock / below-minimum SKUs & low picking bins (`query_low_or_oos_skus`)
  - **Action `16`**: Reserve-to-picking replenishment task with approval preview (`create_replenishment_task`)
- [x] **Multi-Agent Graph, FastAPI & Streamlit UI**
  - LangGraph `Coordinator -> Insights / Execution -> HITL Gate -> Guarded Tools` with `SqliteSaver`
  - FastAPI endpoints: `GET /health`, `POST /agent/chat`, `POST /hitl`, `GET /audit/tasks`, `GET /audit/logs`
  - Streamlit chat UI (`frontend/app.py`) with Approve/Reject card & live SQLite sidebar

---

## 2. Live Run & Verification Results

### Issue Found & Fixed During Live Run
- **Bug caught**: `query_low_or_oos_skus` initially used a hardcoded threshold (`picking_available_qty < 20`), which falsely flagged healthy SKUs (`SKU-12` and `SKU-13` in `BIN-PK-04`) as low.
- **Fix applied**: Updated [apps/services/mock_systems/wms.py](apps/services/mock_systems/wms.py) to compare `picking_available_qty < s.min_stock_level` dynamically per SKU.

### Observed Command Results (After Final Edit)
- **Automated Tests (`uv run pytest -v`)**: **6 passed in 1.54s** *(using offline `StubCopilotLLM` + isolated SQLite DBs)*
  - `test_seed_data_invariants` — PASSED
  - `test_activity_04_deterministic_low_and_oos` — PASSED
  - `test_activity_16_validation_and_wh01_scope` — PASSED
  - `test_guardrails_idempotency_and_simulated_failure` — PASSED
  - `test_full_graph_insight_missing_reject_and_approve` — PASSED
  - `test_fastapi_endpoints_and_audit_routes` — PASSED
- **Seed & Live Query Run (`data/warehouse.db`)**:
  - `SEEDED`: `20` SKUs, `8` staff, `11` bins, `2` warehouses
  - **Activity `04` Low/OOS SKUs (`3`)**: `SKU-05` (`0`, `OUT_OF_STOCK`), `SKU-18` (`9`, `BELOW_MINIMUM`), `SKU-01` (`28`, `BELOW_MINIMUM`)
  - **Activity `04` Low Picking Bins (`4`)**: `BIN-PK-05` (`SKU-05`: `0`), `BIN-PK-02` (`SKU-02`: `6`), `BIN-PK-01` (`SKU-01`: `8`), `BIN-PK-03` (`SKU-18`: `9`)
- **Live FastAPI Server (`uvicorn apps.api.app:app --port 8000`)**:
  - `GET /health` → `200 {'status': 'ok'}`
  - `GET /audit/tasks` → `200`
  - `GET /audit/logs` → `200`
- **Frontend Check**:
  - `uv run python -m py_compile frontend/app.py` → Exit code `0` (`Streamlit, version 1.68.0`)

### Current Setup Note (For Live LLM Chat)
- `.env` is **not created yet** (`.env.example` exists). Live `/agent/chat` calls with a real LLM require copying `.env.example` to `.env` and adding your API key (`GEMINI_API_KEY` or `OPENAI_API_KEY`).

---

## 3. Activity Coverage Progress (`2 / 30` Complete)

| Group | Activities | Status |
| :--- | :--- | :---: |
| **Insights (`01–10`)** | `04` (Low/OOS SKUs & picking bins) | **1 / 10 Done** (`01–03, 05–10` pending in Slice 2) |
| **Execution (`11–30`)** | `16` (Replenishment task with HITL gate) | **1 / 20 Done** (`11–15, 17–30` pending in Slices 3–4) |

---

## 4. Next Planned Slices

1. **Slice 2 (Insights `01–10`)**: Implement all remaining 9 deterministic read-only queries (`inbound`, `yesterday variance`, `at-risk outbound`, `zone capacity`, `ageing/expiry`, `count discrepancies`, `picking efficiency`, `shift workload`, `daily priorities`) + `tests/test_insights.py`.
2. **Slice 3 (Execution `11–20`)**: Implement Inbound (`11–14`) and Inventory (`15, 17–20`) mock systems + tools + HITL previews + tests.
3. **Slice 4 (Execution `21–30` & Submission Package)**: Implement Outbound (`21–26`), Ops/Service Desk (`27–30`), full 30-activity test report (`docs/test_results.md`), AI usage log (`docs/ai_usage_log.md`), and demo capture (`demo/`).
