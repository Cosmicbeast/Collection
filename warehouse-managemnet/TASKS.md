# Warehouse Manager Copilot — Task Checklist

Use this file as your step-by-step checklist from start to submission. Check off each box (`[x]`) as you finish it.

---

## Step 0: Environment & Mini Warm-Up Demos
- [ ] **0.1** Install Python 3.11+ and Git; create a virtual environment (`python -m venv .venv`).
- [ ] **0.2** Create `.env` for your LLM API key and add `.env`, `.venv/`, and `*.db` to `.gitignore`.
- [ ] **0.3** Watch short crash videos on `venv`/`dotenv`, `sqlite3`, `Pydantic`, LLM tool calling, and `Streamlit`.
- [ ] **0.4** Build **Demo 1** (`project1/`): 1 small SQLite table + 2 read functions + LLM Q&A bot.
- [ ] **0.5** Build **Demo 2** (`project2/`): Action bot that asks for missing details, shows a Preview, asks Approve/Reject, and avoids duplicate writes.
- [ ] **0.6** Build **Demo 3**: Combine Demo 1 + Demo 2 with a Coordinator that handles a follow-up question (e.g., *"Which item is low?"* -> *"Reorder that one"*).

---

## Step 1: Design Requirements & Database Schema
- [ ] **1.1** Review all 30 activities and list required inputs, outputs, and validation rules for each.
- [ ] **1.2** Design SQLite tables covering the 4 simulated systems + safety logs:
  - **ERP / OMS**: `purchase_orders`, `outbound_orders`, `daily_volume_targets`
  - **WMS**: `warehouses`, `bins`, `skus`, `inventory_batches`, `stock_counts`, `pick_logs`, `stock_transfers`
  - **TMS / HR**: `deliveries`, `dock_appointments`, `shipments`, `staff`, `shifts`
  - **Task / Service Desk**: `tasks`, `tickets`, `notifications`
  - **Safety / Engineering**: `audit_logs`, `idempotency_keys`
- [ ] **1.3** Save your schema in `src/db/schema.sql` (or SQLAlchemy models).

---

## Step 2: Create Synthetic Data (`seed.py`)
- [ ] **2.1** Seed **1 primary warehouse** (`WH-01`) with multiple zones, picking/reserve bins (with max capacities), and docks.
- [ ] **2.2** Seed **1 secondary warehouse** (`WH-02`) for stock transfer requests.
- [ ] **2.3** Seed **15–30 SKUs** with batches, expiry dates, minimum stock thresholds, on-hand stock, and reserved stock.
- [ ] **2.4** Seed **14+ days** of warehouse activity (inbound deliveries, receipts, picks, dispatches, labour hours, daily volume plans).
- [ ] **2.5** Seed **5–10 staff** members with roles, shifts, availability, and current workload.
- [ ] **2.6** Seed **realistic exceptions** so every insight question (01–10) finds real issues:
  - At least 1–2 deliveries due or overdue today
  - Variance between yesterday's planned vs actual receiving/dispatch
  - At least 1–2 outbound orders at risk of missing dispatch deadline
  - SKUs out of stock or below minimum level
  - At least 1 storage zone nearly full (e.g., >85–90% capacity)
  - Ageing, slow-moving, or near-expiry batches
  - SKUs with expected vs counted stock discrepancies
  - Understaffed or overloaded shift(s)

---

## Step 3: Build Mock Systems & Safety Guardrails
- [ ] **3.1** Build mock tool modules for **ERP/OMS**, **WMS**, **TMS/HR**, and **Task/Service Desk** backed by SQLite (so every write persists).
- [ ] **3.2** Define **Pydantic** input/output schemas for every tool.
- [ ] **3.3** Add mandatory validation & guardrails inside the tool layer:
  - [ ] Verify IDs exist (`sku_id`, `bin_id`, `order_id`, `staff_id`, `delivery_id`, `task_id`).
  - [ ] Verify quantities are positive and never exceed available unreserved stock.
  - [ ] Verify target bin has enough remaining capacity before putaway/replenishment/transfer.
  - [ ] Restrict operations to the manager's warehouse (`WH-01`), allowing `WH-02` only as a transfer destination.
  - [ ] Add **idempotency check** (`idempotency_key`) to block duplicate writes.
  - [ ] Add **audit logging** for every agent call, tool execution, approval, rejection, and error.
  - [ ] Add a test/debug flag to simulate a tool failure cleanly.

---

## Step 4: Build the Insights Agent (Activities 01–10, Read-Only)
Write deterministic Python query/calculation functions (no LLM math!) and connect them to the read-only Insights Agent:
- [ ] **01** Inbound deliveries due or overdue today (expected time & status)
- [ ] **02** Yesterday's receiving & dispatch volumes vs plan (variance)
- [ ] **03** Outbound orders at risk of missing dispatch deadlines (with reason)
- [ ] **04** SKUs out of stock or below minimum levels (available quantity)
- [ ] **05** Storage zones nearly full (occupied vs total bin capacity)
- [ ] **06** Ageing, slow-moving, or nearing-expiry stock (age or expiry date)
- [ ] **07** SKUs with stock-count discrepancies (expected vs counted qty)
- [ ] **08** Picking efficiency (units picked per labour hour & pick accuracy)
- [ ] **09** Shifts understaffed or overloaded (workload vs available staff)
- [ ] **10** Today's top priorities (prioritized overdue work & operational risks)

---

## Step 5: Build the Execution Agent (Activities 11–30, Approve-Before-Write)
Ensure **every** action follows: *Collect missing fields -> Show Preview -> Ask Approval -> Execute only on Approve -> Save & return Reference ID & Status* (or leave DB unchanged on Reject):
- [ ] **11** Schedule an inbound dock appointment (delivery + time slot)
- [ ] **12** Assign an unloading and goods-receipt task to an operator
- [ ] **13** Record a goods-receipt discrepancy (missing, excess, or damaged)
- [ ] **14** Create a quality inspection task for a received batch
- [ ] **15** Assign a putaway task (SKU, quantity, destination bin)
- [ ] **16** Create a replenishment task (reserve stock -> picking bin)
- [ ] **17** Assign a cycle-count task (SKU, bin, or zone)
- [ ] **18** Raise a stock adjustment request (verified count discrepancy)
- [ ] **19** Request quarantine or disposal (damaged or expired stock)
- [ ] **20** Create a stock transfer request (between bins or warehouses)
- [ ] **21** Create a picking task for an outbound order & assign an operator
- [ ] **22** Reprioritize an urgent outbound order in the picking queue
- [ ] **23** Assign a packing and shipment verification task for a picked order
- [ ] **24** Schedule a dispatch dock slot and vehicle loading task
- [ ] **25** Record shipment handover (order, carrier, reference number)
- [ ] **26** Create a return inspection and restocking task for returned goods
- [ ] **27** Request shift coverage or reassign work to an available operator
- [ ] **28** Raise a maintenance or safety ticket (equipment or warehouse zone)
- [ ] **29** Update, close, or escalate an existing task (notes & owner)
- [ ] **30** Send a mock daily warehouse performance summary to the operations manager

---

## Step 6: Build Coordinator & Conversation Memory
- [ ] **6.1** Build the **Coordinator** to detect user intent and route to `Insights Agent`, `Execution Agent`, or both.
- [ ] **6.2** Keep conversation state/history so follow-up questions work (e.g., *"Which picking bins are low?"* -> *"Replenish the lowest one and assign to Ravi"*).
- [ ] **6.3** Ensure the Coordinator combines results cleanly and never claims a failed or unapproved action succeeded.

---

## Step 7: Build Simple Web Chat UI (Streamlit)
- [ ] **7.1** Create `app.py` using Streamlit (`st.chat_message`, `st.session_state`).
- [ ] **7.2** Render clear markdown tables/summaries for Insights responses.
- [ ] **7.3** Render a clear **Action Preview** card with **Approve** and **Reject** buttons before any write executes.
- [ ] **7.4** Add a small sidebar panel showing recent tasks/audit logs so you can visually verify DB changes live.

---

## Step 8: Test & Package All 6 Submission Deliverables
- [ ] **8.1** Write `pytest` tests covering all **30 activities**.
- [ ] **8.2** Write negative/edge-case tests for:
  - [ ] **Missing data** (bot asks for missing details instead of guessing)
  - [ ] **Denied approval** (database row count & values remain unchanged)
  - [ ] **Tool failure** (graceful error message; never reports success)
  - [ ] **Duplicate request** (blocked by idempotency; no double write)
- [ ] **8.3** Prepare Submission Deliverable 1: Requirements, assumptions & implementation plan (`docs/requirements_and_plan.md`).
- [ ] **8.4** Prepare Submission Deliverable 2: Architecture diagram, agent roles, workflows & tool/API contracts (`docs/architecture.md`).
- [ ] **8.5** Prepare Submission Deliverable 3: Runnable code, sample data & `README.md` with exact setup steps.
- [ ] **8.6** Prepare Submission Deliverable 4: Saved test cases & results for all 30 activities + edge cases (`docs/test_results.md`).
- [ ] **8.7** Prepare Submission Deliverable 5: AI usage evidence — prompts used, generated code reviewed, bugs found & fixed (`docs/ai_usage_log.md`).
- [ ] **8.8** Prepare Submission Deliverable 6: Short demo (video/screenshots/script) showing **Insights -> Action -> Approval -> Persisted Verification** + known limitations.
