# AI Usage Evidence Log (Deliverable #5)

## 1. Workflow & Customizations Used
- **Custom Rule & Skill**: Created [AGENTS.md](../AGENTS.md) and `.agents/skills/senior-mentor-planner/SKILL.md` to enforce spec-first understanding, plain-English explanations, architecture blueprinting before coding, and incremental vertical-slice delivery.
- **Reference Architecture Review**: Audited `0xAgamy/enterprise_agent_platform`; adopted its modular `apps/` + `frontend/` layout, YAML prompt externalization, per-agent iteration bounds, and LangGraph `interrupt()`/`Command` HITL pattern with rejection `tool_calls` sanitization—while intentionally dropping Postgres/Alembic, Qdrant VectorDB, Docker, and FastMCP to keep the assignment lean and zero-setup with SQLite.

---

## 2. Key Prompts & Increments
1. **Assignment Breakdown & Blueprint Planning**: Mapped all 30 activities into `AGENT_ARCHITECTURE.md`, `STRUCTURE.md`, and `ER_DIAGRAM.md` before writing code.
2. **Slice 1 (Core End-to-End Loop)**: Implemented 22-table `schema.sql`, `seed.py`, `guardrails.py`, Activity `04` + `16`, LangGraph `StateGraph` + `SqliteSaver`, FastAPI, and Streamlit UI.
3. **Slice 2 (Insights `01–10`)**: Implemented deterministic SQL/Python queries across `tms_hr.py`, `erp_oms.py`, `wms.py`, and `service_desk.py`.
4. **Slice 3 & 4 (Execution `11–30`)**: Implemented shared validation/persistence helpers in `common.py` and unified all 20 action tools behind `execution_registry.py` and the universal `hitl_gate.py`.

---

## 3. Issues Caught During Human Review & Live Verification (and How They Were Fixed)

| Issue Found | Where Caught | Root Cause & Fix Applied |
| :--- | :--- | :--- |
| **False low-picking-bin alerts (`BIN-PK-04`)** | Live `seed_database()` + `query_low_or_oos_skus()` run | Hardcoded `< 20` threshold flagged `SKU-12` (`16 >= 10` min) and `SKU-13` (`14 >= 8` min). Replaced with dynamic `HAVING picking_available_qty < s.min_stock_level`. |
| **Deprecated Gemini model (`404 NOT_FOUND`) & `504` timeouts** | Live Gemini API smoke check | `gemini-2.5-flash` returned `404` for new keys, and default Gemini 3.5 thinking exceeded `15–60s` timeout. Switched default to `gemini-3.5-flash-lite` with `thinking_level="minimal"` (~`2s` per call). |
| **Gemini "model prefilling not supported" error & list content blocks** | Live multi-turn `CoordinatorAgent` trace | Trailing `AIMessage` after specialist return and cross-agent `tool_calls` caused Gemini validation errors, and `response.content` returned `[{type: 'text', ...}]`. Added `apps/agents/message_utils.py` (`extract_text`, `project_messages_for_specialist`) and `_build_coordinator_messages` trailing user instruction. |
| **Streamlit `ModuleNotFoundError: No module named 'frontend'`** | Running `streamlit run frontend/app.py` | Streamlit puts `frontend/` rather than repo root on `sys.path`. Added `_PROJECT_ROOT` to `sys.path` in `frontend/app.py` and verified via `streamlit.testing.v1.AppTest`. |
| **Slow-moving `SKU-10`/`SKU-11` accidentally picked & `100%` pick accuracy** | Slice 2 `seed.py` audit | Loop picked `SKU-10`/`SKU-11` and had zero pick discrepancies. Updated `seed.py` to exclude slow-moving SKUs from recent picks and add realistic pick variances. |
| **`AFTERNOON` shift flagged `UNDERSTAFFED_AND_OVERLOADED`** | `tests/test_insights.py` run | `staff_count <= 1` overlapped with explicit `OVERLOADED` status. Refined status classification in `tms_hr.py`. |
| **Missing-slot replenishment guessing (`qty`)** | Live multi-turn `execution.yml` test | Prompt allowed inferring `min_stock_level` or `min_stock_level - available_qty`; updated `execution.yml` to explicitly forbid inferred quantities and ask for missing units/bins instead of guessing. |
| **Streamlit deprecation warnings & `AppTest` path quirk** | Live UI server + `tests/test_ui.py` | Replaced `use_container_width=True` with `width="stretch"` and passed resolved absolute `Path` to `AppTest.from_file(...)`. |
| **Compound Insights + Execution handoff & combine** | Live Gemini compound test & `graph.py` | Updated `_execution_edge` in `graph.py` + `coordinator.yml` to combine multi-agent results, and added trailing-`AIMessage` guard in `project_messages_for_specialist` (`message_utils.py`) to avoid Gemini prefilling `500` errors on Insights→Execution handoffs. |
| **4-System Schema & Clock Drift Audit** | Audit of `ERP/OMS`, `WMS`, `TMS/HR`, `Task/Desk` vs `schema.sql` & `warehouse.db` | Added `staff.availability`, `tasks.description/due_date`, `tickets.due_date/notes/updated_at` (+ additive DB migrations), enforced unreserved-stock check on Activity `19`, overload/availability guards on Activity `27`, duplicate dock booking block on `11`/`24`, midnight `ensure_database_current()` sync, and full PO/batch/count/pick exposure in UI & `/audit/warehouse`. |
