# Requirements, Assumptions & Implementation Plan (Deliverable #1)

## 1. Objective
Build a natural-language **Warehouse Manager Copilot** for one managed distribution warehouse (`WH-01`) with at least two specialized AI agents (**Insights Agent** and **Execution Agent**) coordinated by a **Coordinator Agent**, backed by simulated persistent ERP/OMS, WMS, TMS/HR, and Service Desk tools in SQLite and a simple web chat UI.

---

## 2. Functional Requirements

### Read-Only Insights (`01–10`)
- Must retrieve real data from SQLite, perform all math deterministically in Python/SQL (never by LLM guesswork), and explain results with dates, exact figures, SKU names, and actionable recommendations:
  - `01` Inbound deliveries due or overdue today (`expected_at`, `status`)
  - `02` Yesterday's receiving and dispatch vs. plan (variance & %)
  - `03` Outbound orders at risk of missing dispatch deadlines + blocker reasons
  - `04` SKUs out of stock or below minimum levels + low picking bins
  - `05` Storage zones nearly full (`occupied_units` vs `capacity_units`)
  - `06` Ageing, slow-moving, and near-expiry stock batches
  - `07` Stock-count discrepancies (`expected_qty` vs `counted_qty`)
  - `08` Picking efficiency (units per labour hour & pick accuracy %)
  - `09` Understaffed or overloaded shifts (workload vs available staff capacity)
  - `10` Daily priorities ranked by operational urgency and severity

### Approval-Gated Task Execution (`11–30`)
- Every action follows: **Collect missing/ambiguous details → Validate constraints → Show Preview → Request explicit Approval → Persist only if Approved → Return Reference ID & Status** (`11–30` across inbound, inventory, outbound, workforce, tickets, task updates, and daily summary).
- Rejected previews leave all warehouse business tables unchanged while recording a `REJECTED` event in `audit_logs`.

### Multi-Turn Context & Guardrails
- Support follow-up references across turns (e.g., *"Which picking bins are low?"* → *"Replenish SKU-02..."*).
- Validate IDs, positive quantities, unreserved stock, bin free capacity, and dock overlap.
- Restrict operational mutations to `WH-01` (permitting `WH-02` only as a stock transfer partner in Activity `20`).
- Prevent duplicate writes via `idempotency_keys`, handle tool errors honestly, log every call in `audit_logs`, and keep API keys strictly in `.env`.

---

## 3. Explicit Assumptions & Business Rules

1. **Managed Warehouse Scope**: `WH-01` is the sole managed warehouse; `WH-02` exists strictly as a transfer destination (`20`). Sourcing operational tasks or transfers from `WH-02` is blocked.
2. **Action Request Semantics (`18`, `19`, `20`)**: Raising a stock adjustment (`18`), quarantine/disposal (`19`), or transfer (`20`) creates a tracked `stock_requests` record (`status = SUBMITTED`) without immediately mutating `inventory_batches.on_hand_qty`, keeping physical inventory balances auditable.
3. **Demo Clock (`DEMO_TODAY`)**: `seed.py` generates `16` days of data relative to `DEMO_TODAY` (defaulting to current local date, or pinned in `.env`) so "today", "yesterday", and `14+`-day queries remain deterministic anytime.
4. **Thresholds**:
   - Zone nearly full (`05`): `>= 85.0%` occupied
   - Near expiry (`06`): `<= 30 days` remaining; Ageing: `>= 45 days` old; Slow-moving: `0` picks in `14` days
   - Low picking bin (`04`): `picking_available_qty < min_stock_level`
5. **Rejection Integrity**: Rejecting a preview leaves all business tables untouched and writes only an audit entry (`decision = REJECTED`) in `audit_logs`.

---

## 4. Phased Implementation Plan (Completed)
- **Slice 1**: Environment, 22-table SQLite schema, 16-day seed data, Guardrails, Activity `04`, Activity `16`, LangGraph + Universal HITL Gate, FastAPI + Streamlit UI.
- **Slice 2**: All 10 Insights (`01–10`) across `tms_hr.py`, `erp_oms.py`, `wms.py`, `service_desk.py` + `tests/test_insights.py`.
- **Slice 3 & 4**: All 20 Execution tools (`11–30`) unified in `execution_registry.py` + `tests/test_execution_all.py` + submission docs & live verification.
