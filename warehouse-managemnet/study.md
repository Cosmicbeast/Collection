# Slice 1 Study Guide — What Is Doing What

Think of this whole Slice 1 app as **your normal FastAPI + SQLite + Streamlit app**, with an **AI routing & approval layer** placed safely in the middle.

---

## 1. Big Picture: Who Talks to Whom?

1. **`frontend/app.py` (Streamlit UI)**
   - Shows chat messages and a sidebar of live SQLite `tasks` + `audit_logs`.
   - Calls FastAPI (`POST /agent/chat` or `POST /hitl`).
   - When the backend replies `status = "awaiting_approval"`, Streamlit pauses chat and renders **Approve & Execute** / **Reject** buttons.

2. **`apps/api/` (FastAPI Backend — Familiar REST Layer)**
   - `app.py`: Registers `/agent`, `/hitl`, `/audit`, and `/health`.
   - `dependencies/dependencies.py`: Auto-seeds `warehouse.db` if missing, builds the LLM client, and compiles the LangGraph workflow once.
   - `routes/agent_route.py` (`POST /agent/chat`): Sends your message + `thread_id` into the graph.
   - `routes/hitl_route.py` (`POST /hitl`): Resumes a paused graph thread with `approved=True` or `approved=False`.
   - `routes/audit_route.py` (`GET /audit/tasks`, `GET /audit/logs`): Lets the UI inspect persisted DB rows directly.

3. **`apps/agents/` (The AI Layer — What's New to Learn)**
   - `models/agents_state.py`: The **shared state object** passed between every node in LangGraph (holds `messages`, `pending_preview`, and per-agent `iterations` counters so agents can't loop forever).
   - `models/schemas.py`: **Pydantic models** forcing strict structure (`CoordinatorResponse` for routing, `ReplenishmentInput` for tool arguments, `ActionPreview` for approval cards).
   - `prompts/*.yml`: System instructions kept outside Python code so you can read and tune agent behavior easily.
   - `coordinator/coordinator_agent.py`: Reads your message + history and outputs JSON deciding `"insights_agent"`, `"execution_agent"`, or `"end"`.
   - `insights/insights_agent.py`: **Read-only** specialist. Only has `get_low_or_oos_skus` bound to it — physically cannot change database rows.
   - `execution/execution_agent.py`: **Write-prep** specialist. Checks if all required arguments (`sku_id`, `qty`, `source_bin_id`, `dest_bin_id`, `owner`) are present; if not, asks you instead of guessing.
   - `hitl/hitl_gate.py`: **The Safety Gate!** Every write tool call lands here first:
     1. Validates IDs, reserve stock, bin capacity, and `WH-01` scope **before** even showing a preview.
     2. Calls `interrupt(preview)` — LangGraph freezes the exact state in `checkpoints.db`.
     3. If you click **Reject**: writes `REJECTED` only to `audit_logs`, strips the unexecuted `tool_calls` from `AIMessage` so future turns don't crash, and leaves all business tables untouched.
     4. If you click **Approve**: jumps to `execution_tools_node`, which executes the write with an `idempotency_key`.
   - `graph.py`: Wires all nodes and conditional edges into a `StateGraph` backed by `SqliteSaver`.

4. **`apps/agents/tools/guardrails.py` (The Bouncer)**
   - Runs around every read/write:
     - **Idempotency**: Checks `idempotency_keys` table so clicking Approve twice never creates two tasks.
     - **Failure simulation**: Checks `SIMULATE_TOOL_FAILURE` so we can prove failed writes never claim success.
     - **Audit log**: Records every read (`AUTO_READ`), `APPROVED`, `REJECTED`, and `FAILED` event in `audit_logs`.

5. **`apps/services/` (Pure Backend & Database — No AI Here!)**
   - `stores/sqlite_db/schema.sql`: All 22 tables for the 4 mock systems + safety logs.
   - `stores/sqlite_db/database.py`: Opens a fresh per-request SQLite transaction (`with get_db_connection() as conn:`) and rolls back on error.
   - `stores/sqlite_db/seed.py`: Seeds `WH-01`, `WH-02`, `20` SKUs, `8` staff, and `16` days of data relative to `DEMO_TODAY`.
   - `mock_systems/wms.py`: Pure deterministic SQL & business validation (`query_low_or_oos_skus`, `create_replenishment_task`). **Notice: zero LLM code touches SQL directly!**

---

## 2. How to Run Slice 1 Locally

```powershell
# 1. Copy .env.example to .env and paste your GEMINI_API_KEY (or OPENAI_API_KEY)
Copy-Item .env.example .env

# 2. Run automated offline tests (no API key needed)
uv run pytest tests/test_slice1.py -v

# 3. Terminal 1: Start FastAPI backend
uv run uvicorn apps.api.app:app --reload

# 4. Terminal 2: Start Streamlit UI
uv run streamlit run frontend/app.py
```


---

## 3. Slice 2 Study Notes — How the 10 Read-Only Insights (`01–10`) Work

Notice how Slice 2 organized the 10 read-only questions cleanly by **business system** (instead of dumping 10 giant SQL queries into one file):

1. **`apps/services/mock_systems/tms_hr.py`** (*Transport & Staff*)
   - `query_inbound_deliveries_due_today` (**01**): Looks for today's or overdue inbound deliveries and joins any scheduled dock appointment.
   - `query_shift_workload_balance` (**09**): Groups today's shifts (`MORNING`, `AFTERNOON`, `NIGHT`) and compares `assigned_hours` vs `capacity_hours`.

2. **`apps/services/mock_systems/erp_oms.py`** (*Orders & Daily Targets*)
   - `query_yesterday_volume_variance` (**02**): Compares `yesterday` (`DEMO_TODAY - 1`) in `daily_volume_targets` against actual received/dispatched quantities.
   - `query_at_risk_outbound_orders` (**03**): Checks open outbound orders due today and attaches concrete reasons (`Insufficient available stock`, `still PENDING/PICKING`, `No outbound dispatch dock appointment`).

3. **`apps/services/mock_systems/wms.py`** (*Warehouse Stock, Bins, Counts & Picks*)
   - `query_low_or_oos_skus` (**04**): Finds OOS/below-min SKUs and low picking bins + reserve sources.
   - `query_zone_capacity_utilization` (**05**): Groups `WH-01` bins by `zone` (`occupied_units / capacity_units * 100`), flagging `>= 85%`. *(Explicitly filters `warehouse_id = 'WH-01'` so `WH-02` never leaks into capacity numbers.)*
   - `query_ageing_and_expiring_stock` (**06**): Computes batch age in days, days to `expiry_date` (`<= 30` days), and recent 14-day pick counts (`0` picks = `SLOW_MOVING`).
   - `query_stock_count_discrepancies` (**07**): Finds `stock_counts` rows where `counted_qty != expected_qty`.
   - `query_picking_efficiency` (**08**): Computes `units_per_labour_hour`, `pick_accuracy_pct`, `exact_order_accuracy_pct`, and per-operator breakdown from `pick_logs`.

4. **`apps/services/mock_systems/service_desk.py`** (*Daily Triage*)
   - `query_daily_priorities` (**10**): Calls `01, 03, 04, 05, 06, 07, 09` and sorts every real operational issue by severity (`CRITICAL` → `HIGH` → `MEDIUM`) so the AI never guesses what is most urgent.


---

## 4. Slices 3 & 4 Study Notes — How All 20 Actions (`11–30`) Stay Clean

Instead of writing 20 separate approval workflows, every single write action shares **one pipeline**:

1. **Shared DB Helpers (`apps/services/mock_systems/common.py`)**
   - `resolve_staff_member`, `assert_sku_exists`, `assert_bin_in_warehouse`, `insert_task`, `insert_stock_request`, `validate_dock_slot`, and `book_dock_appointment` eliminate duplicate SQL across all 20 actions.
2. **4 Domain Tool Files + 1 Central Registry (`apps/agents/tools/execution_registry.py`)**
   - `inbound_tools.py` (`11–14`), `inventory_tools.py` (`15–20`), `outbound_tools.py` (`21–26`), `ops_desk_tools.py` (`27–30`) are merged into `ALL_EXECUTION_TOOLS`, `ALL_PREVIEW_VALIDATORS`, and `ALL_GUARDED_RUNNERS`.
3. **Universal HITL Gate (`apps/agents/hitl/hitl_gate.py`)**
   - Any action `11–30` picked by `ExecutionAgent` is pre-validated first, paused via `interrupt(ActionPreview)`, audited on **Reject** without touching business tables, and executed with an `idempotency_key` on **Approve**.
