# Warehouse Manager Copilot — Task Checklist

Use this file as your step-by-step checklist from start to submission. Check off each box (`[x]`) as you finish it.

---

## Step 0: Environment & Mini Warm-Up Demos
- [x] **0.1** Install Python 3.11+ and Git; create a virtual environment (`uv sync` / `.venv`, Python `3.12.10`).
- [x] **0.2** Create `.env` for your LLM API key and add `.env`, `.venv/`, `data/`, and `*.db` to `.gitignore`.
- [ ] **0.3** *(Optional self-study)* Watch short crash videos on `venv`/`dotenv`, `sqlite3`, `Pydantic`, LLM tool calling, and `Streamlit`.
- [ ] **0.4** *(Skipped — built directly in `warehouse-managemnet`)* Demo 1 (`project1/`).
- [ ] **0.5** *(Skipped — built directly in `warehouse-managemnet`)* Demo 2 (`project2/`).
- [ ] **0.6** *(Skipped — built directly in `warehouse-managemnet`)* Demo 3 (2-Agent Router).

---

## Step 1: Design Requirements & Database Schema
- [x] **1.1** Review all 30 activities and list required inputs, outputs, and validation rules ([docs/requirements_and_plan.md](../docs/requirements_and_plan.md), [docs/TOOL_CONTRACTS.md](../docs/TOOL_CONTRACTS.md)).
- [x] **1.2** Design SQLite tables covering the 4 simulated systems + safety logs ([docs/ER_DIAGRAM.md](../docs/ER_DIAGRAM.md)):
  - **ERP / OMS**: `purchase_orders`, `outbound_orders`, `daily_volume_targets`
  - **WMS**: `warehouses`, `bins`, `skus`, `inventory_batches`, `gr_discrepancies`, `stock_counts`, `pick_logs`, `stock_requests`
  - **TMS / HR**: `deliveries`, `docks`, `dock_appointments`, `shipments`, `staff`, `shifts`
  - **Task / Service Desk**: `tasks`, `tickets`, `notifications`
  - **Safety / Engineering**: `audit_logs`, `idempotency_keys`
- [x] **1.3** Save your schema in [apps/services/stores/sqlite_db/schema.sql](../apps/services/stores/sqlite_db/schema.sql).

---

## Step 2: Create Synthetic Data (`seed.py`)
- [x] **2.1** Seed **1 primary warehouse** (`WH-01`) with multiple zones (`Z-RCV`, `Z-PICK`, `Z-RES`, `Z-COLD`, `Z-QRN`), picking/reserve bins (with max capacities), and docks.
- [x] **2.2** Seed **1 secondary warehouse** (`WH-02`) for stock transfer requests.
- [x] **2.3** Seed **15–30 SKUs** (`20` SKUs) with batches, expiry dates, minimum stock thresholds, on-hand stock, and reserved stock.
- [x] **2.4** Seed **14+ days** (`16` days relative to `DEMO_TODAY`) of warehouse activity (inbound deliveries, receipts, picks, dispatches, labour hours, daily volume plans).
- [x] **2.5** Seed **5–10 staff** (`8` staff) members with roles, shifts, availability, and current workload.
- [x] **2.6** Seed **realistic exceptions** in [apps/services/stores/sqlite_db/seed.py](../apps/services/stores/sqlite_db/seed.py) so every insight question (01–10) finds real issues.

---

## Step 3: Build Mock Systems & Safety Guardrails
- [x] **3.1** Build mock tool modules for **ERP/OMS** (`erp_oms.py`), **WMS** (`wms.py`), **TMS/HR** (`tms_hr.py`), and **Task/Service Desk** (`service_desk.py`) backed by SQLite.
- [x] **3.2** Define **Pydantic** input/output schemas for every tool ([apps/agents/models/schemas.py](../apps/agents/models/schemas.py)).
- [x] **3.3** Add mandatory validation & guardrails ([apps/agents/tools/guardrails.py](../apps/agents/tools/guardrails.py), [apps/services/mock_systems/common.py](../apps/services/mock_systems/common.py)):
  - [x] Verify IDs exist (`sku_id`, `bin_id`, `order_id`, `staff_id`, `delivery_id`, `task_id`).
  - [x] Verify quantities are positive and never exceed available unreserved stock.
  - [x] Verify target bin has enough remaining capacity before putaway/replenishment/transfer.
  - [x] Restrict operations to the manager's warehouse (`WH-01`), allowing `WH-02` only as a transfer partner in Activity `20`.
  - [x] Add **idempotency check** (`idempotency_key`) to block duplicate writes.
  - [x] Add **audit logging** (`audit_logs`) for every agent call, tool execution, approval, rejection, and error.
  - [x] Add a test/debug flag (`SIMULATE_TOOL_FAILURE`) to simulate a tool failure cleanly.

---

## Step 4: Build the Insights Agent (Activities 01–10, Read-Only)
All deterministic Python/SQL queries + read tools implemented in [apps/agents/tools/insights_tools.py](../apps/agents/tools/insights_tools.py):
- [x] **01** Inbound deliveries due or overdue today (`get_inbound_deliveries_status`)
- [x] **02** Yesterday's receiving & dispatch volumes vs plan (`get_yesterday_volume_variance`)
- [x] **03** Outbound orders at risk of missing dispatch deadlines (`get_at_risk_outbound_orders`)
- [x] **04** SKUs out of stock or below minimum levels (`get_low_or_oos_skus`)
- [x] **05** Storage zones nearly full (`get_zone_capacity_utilization`)
- [x] **06** Ageing, slow-moving, or nearing-expiry stock (`get_ageing_and_expiring_stock`)
- [x] **07** SKUs with stock-count discrepancies (`get_stock_count_discrepancies`)
- [x] **08** Picking efficiency (`get_picking_efficiency`)
- [x] **09** Shifts understaffed or overloaded (`get_shift_workload_balance`)
- [x] **10** Today's top priorities (`get_daily_priorities`)
- [x] *Bonus*: Added read-only lookup tools (`list_warehouse_staff`, `lookup_persisted_records_and_audit`, `list_skus_and_bins`) for chat verification.

---

## Step 5: Build the Execution Agent (Activities 11–30, Approve-Before-Write)
Every action routes through [apps/agents/hitl/hitl_gate.py](../apps/agents/hitl/hitl_gate.py) and [apps/agents/tools/execution_registry.py](../apps/agents/tools/execution_registry.py):
- [x] **11** Schedule an inbound dock appointment (`schedule_inbound_dock_tool`)
- [x] **12** Assign an unloading and goods-receipt task (`assign_unloading_task_tool`)
- [x] **13** Record a goods-receipt discrepancy (`record_gr_discrepancy_tool`)
- [x] **14** Create a quality inspection task (`create_qc_task_tool`)
- [x] **15** Assign a putaway task (`assign_putaway_task_tool`)
- [x] **16** Create a replenishment task (`create_replenishment_task_tool`)
- [x] **17** Assign a cycle-count task (`assign_cycle_count_task_tool`)
- [x] **18** Raise a stock adjustment request (`raise_stock_adjustment_tool`)
- [x] **19** Request quarantine or disposal (`request_quarantine_or_disposal_tool`)
- [x] **20** Create a stock transfer request (`create_stock_transfer_tool`)
- [x] **21** Create a picking task for an outbound order (`create_picking_task_tool`)
- [x] **22** Reprioritize an urgent outbound order (`reprioritize_order_tool`)
- [x] **23** Assign a packing and shipment verification task (`assign_packing_task_tool`)
- [x] **24** Schedule a dispatch dock slot and vehicle loading task (`schedule_dispatch_loading_tool`)
- [x] **25** Record shipment handover (`record_shipment_handover_tool`)
- [x] **26** Create a return inspection and restocking task (`create_return_inspection_tool`)
- [x] **27** Request shift coverage or reassign work (`reassign_or_cover_shift_tool`)
- [x] **28** Raise a maintenance or safety ticket (`raise_maintenance_safety_ticket_tool`)
- [x] **29** Update, close, or escalate an existing task/ticket (`update_task_or_ticket_tool`)
- [x] **30** Send a mock daily warehouse performance summary (`send_daily_summary_tool`)

---

## Step 6: Build Coordinator & Conversation Memory
- [x] **6.1** Build the **Coordinator** ([apps/agents/coordinator/coordinator_agent.py](../apps/agents/coordinator/coordinator_agent.py)) to route to `InsightsAgent`, `ExecutionAgent`, or end.
- [x] **6.2** Keep conversation state/history via LangGraph `SqliteSaver` ([apps/agents/graph.py](../apps/agents/graph.py)).
- [x] **6.3** Combine results cleanly and never claim a failed or unapproved action succeeded.

---

## Step 7: Build Simple Web Chat UI (Streamlit)
- [x] **7.1** Create [frontend/app.py](../frontend/app.py) using Streamlit (`st.chat_message`, `st.session_state`).
- [x] **7.2** Render clear insights responses and **Warehouse & Audit Explorer** tables.
- [x] **7.3** Render a formatted **Approval Required** preview table with **Approve & Execute** and **Reject** buttons.
- [x] **7.4** Add live KPI sidebar + **Audit Trail**, **Persisted Actions**, and **Live Warehouse Data** tabs backed by [apps/api/routes/audit_route.py](../apps/api/routes/audit_route.py).

---

## Step 8: Test & Package All 6 Submission Deliverables
- [x] **8.1** Write `pytest` tests covering all **30 activities** ([tests/test_slice1.py](../tests/test_slice1.py), [tests/test_insights.py](../tests/test_insights.py), [tests/test_execution_all.py](../tests/test_execution_all.py) — `26 passed`).
- [x] **8.2** Write negative/edge-case tests for:
  - [x] **Missing data** (bot asks for missing details instead of guessing)
  - [x] **Denied approval** (database row count & values remain unchanged)
  - [x] **Tool failure** (graceful error message; never reports success)
  - [x] **Duplicate request** (blocked by idempotency; no double write)
- [x] **8.3** Deliverable 1: Requirements, assumptions & implementation plan ([docs/requirements_and_plan.md](../docs/requirements_and_plan.md)).
- [x] **8.4** Deliverable 2: Architecture diagram, agent roles, workflows & tool/API contracts ([docs/AGENT_ARCHITECTURE.md](../docs/AGENT_ARCHITECTURE.md), [docs/STRUCTURE.md](../docs/STRUCTURE.md), [docs/ER_DIAGRAM.md](../docs/ER_DIAGRAM.md), [docs/TOOL_CONTRACTS.md](../docs/TOOL_CONTRACTS.md)).
- [x] **8.5** Deliverable 3: Runnable code, sample data & [README.md](../README.md) with exact setup steps.
- [x] **8.6** Deliverable 4: Saved test cases & results for all 30 activities + edge cases ([docs/test_results.md](../docs/test_results.md)).
- [x] **8.7** Deliverable 5: AI usage evidence ([docs/ai_usage_log.md](../docs/ai_usage_log.md)).
- [x] **8.8** Deliverable 6: Demo script, live captured Insights-to-Action transcript & known limitations ([demo/DEMO_SCRIPT.md](../demo/DEMO_SCRIPT.md), [demo/live_demo_transcript.md](../demo/live_demo_transcript.md)). *(Optionally add a screen recording if your submission requires video.)*
