# Warehouse Manager Copilot — Architecture Mind Map & 30-Activity Mapping

This file helps you **visualize the whole system in your head** before writing code, and maps every single one of the 30 assignment activities to its agent, mock system, tool, and database tables.

---

## 1. System Architecture Mind Map

```mermaid
flowchart LR
    M["Warehouse Manager"] --> UI["Simple Web Chat UI (Streamlit)"]
    UI --> COORD["Coordinator Agent (Intent + Chat Memory)"]

    COORD -->|"Read-Only Queries (01-10)"| INS["Insights Agent"]
    COORD -->|"Action Requests (11-30)"| EXE["Execution Agent"]

    INS -->|"Deterministic Python Read Tools"| VAL["Validation & Guardrail Layer"]
    EXE -->|"1. Collect Missing Info -> 2. Preview -> 3. Wait for Approve/Reject"| GATE{"Manager Approval?"}

    GATE -->|"Rejected"| NOOP["No DB Change + Log Rejection"]
    GATE -->|"Approved"| VAL

    VAL -->|"Pydantic Checks + WH-01 Scope + Idempotency + Audit Log"| MOCK["Mock System Integrations"]

    MOCK --> ERP["ERP / OMS Mock (Orders & Targets)"]
    MOCK --> WMS["WMS Mock (Stock, Bins, Counts, Picks)"]
    MOCK --> TMS["TMS / HR Mock (Docks, Carriers, Staff, Shifts)"]
    MOCK --> DESK["Task & Service Desk Mock (Tasks, Tickets, Alerts)"]

    ERP --> DB[("SQLite DB (warehouse.db)")]
    WMS --> DB
    TMS --> DB
    DESK --> DB
    VAL -->|"Record Every Call"| DB
```

---

## 2. How Both Flows Work (Step-by-Step)

```mermaid
sequenceDiagram
    actor Manager
    participant UI as Streamlit UI
    participant Coord as Coordinator
    participant Insights as Insights Agent
    participant Exec as Execution Agent
    participant Tools as Validated Mock Tools
    participant DB as SQLite DB

    Note over Manager,DB: Flow A: Insights (Activities 01-10)
    Manager->>UI: "Which picking bins are low on stock?"
    UI->>Coord: Message + Chat History
    Coord->>Insights: Route Read-Only Request
    Insights->>Tools: call get_low_stock_skus()
    Tools->>DB: SELECT from skus, bins, inventory_batches
    DB-->>Tools: Exact rows
    Tools-->>Insights: Deterministic JSON figures
    Insights-->>Coord: Answer + dates/numbers + recommendation
    Coord-->>UI: Display Insights response

    Note over Manager,DB: Flow B: Follow-Up Action (Activities 11-30)
    Manager->>UI: "Assign replenishment for that SKU to Ravi"
    UI->>Coord: Message + Context ("that SKU" = SKU-04)
    Coord->>Exec: Route Action Request with resolved context
    Exec->>Tools: Validate SKU, stock, bin capacity, staff_id
    Exec-->>UI: Show Preview Card + Ask Approval
    alt Manager clicks Reject
        Manager->>UI: Reject
        UI->>Exec: Cancel pending action
        Exec->>DB: Log rejection in audit_logs (data unchanged)
        Exec-->>UI: "Cancelled. No changes were saved."
    else Manager clicks Approve
        Manager->>UI: Approve
        UI->>Exec: Execute with idempotency_key
        Exec->>Tools: create_replenishment_task(...)
        Tools->>DB: Check idempotency -> Write task -> Log audit
        DB-->>Tools: Saved (TASK-101)
        Tools-->>Exec: Reference ID + Status
        Exec-->>UI: "Done! Reference ID: TASK-101 (Status: OPEN)"
    end
```

---

## 3. Recommended Code Folder Mind Map

```mermaid
flowchart TD
    ROOT["warehouse-copilot/"] --> APP["app.py (Streamlit Chat UI)"]
    ROOT --> ENV[".env (API Keys - gitignored)"]
    ROOT --> REQ["requirements.txt"]
    ROOT --> SRC["src/"]
    ROOT --> TESTS["tests/ (pytest for all 30 + edge cases)"]
    ROOT --> DOCS["docs/ (Plan, Architecture, Test Results, AI Log)"]

    SRC --> DB_DIR["db/ (schema.sql, database.py, seed.py)"]
    SRC --> MODELS["models/ (Pydantic schemas & tool contracts)"]
    SRC --> TOOLS["tools/ (erp_oms.py, wms.py, tms_hr.py, service_desk.py, guardrails.py)"]
    SRC --> AGENTS["agents/ (coordinator.py, insights_agent.py, execution_agent.py)"]
```

---

## 4. Complete 30-Activity Mapping Table

### Part A — Insights Agent (Read-Only, Activities 01–10)

| # | Activity | Mock System | Suggested Tool Name | DB Tables Read | Deterministic Calculation / Rule |
| :- | :--- | :--- | :--- | :--- | :--- |
| 01 | Inbound deliveries due or overdue today | TMS / ERP | `get_inbound_deliveries_status(date)` | `deliveries`, `purchase_orders` | Filter `expected_time <= end_of_today` & not `COMPLETED`; mark `OVERDUE` if `< now`. |
| 02 | Yesterday's receiving & dispatch vs plan | ERP / WMS | `get_yesterday_volume_variance(date)` | `daily_volume_targets`, `deliveries`, `shipments` | `actual - planned` and `% variance` for receiving and dispatch. |
| 03 | Outbound orders at risk of missing deadline | OMS / WMS / TMS | `get_at_risk_outbound_orders(now)` | `outbound_orders`, `inventory_batches`, `pick_logs`, `dock_appointments` | Flag orders due soon with insufficient stock, unpicked items, or no dock slot. |
| 04 | SKUs out of stock or below minimum | WMS | `get_low_or_oos_skus()` | `skus`, `inventory_batches` | `available = sum(on_hand - reserved)`; flag `available == 0` or `< min_level`. |
| 05 | Storage zones nearly full | WMS | `get_zone_capacity_utilization(threshold)` | `bins` | Group by `zone`: `sum(occupied_units) / sum(capacity_units) * 100`. |
| 06 | Stock ageing, slow-moving, or near expiry | WMS | `get_ageing_and_expiring_stock(days)` | `inventory_batches`, `pick_logs`, `skus` | Flag batches with `expiry_date <= today + N` or low/zero recent picks over 14 days. |
| 07 | SKUs with stock-count discrepancies | WMS | `get_stock_count_discrepancies()` | `stock_counts`, `skus` | Compare `counted_qty - expected_qty != 0`; return variance & last count date. |
| 08 | Picking efficiency & accuracy | WMS | `get_picking_efficiency(date_range)` | `pick_logs` | `sum(units_picked) / sum(labour_hours)` and `accurate_picks / total_picks * 100`. |
| 09 | Shifts understaffed or overloaded | TMS / HR | `get_shift_workload_balance(date)` | `shifts`, `staff`, `tasks`, `outbound_orders` | Compare required workload hours/tasks vs available staff capacity per shift. |
| 10 | What should I address first today? | All | `get_daily_priorities(now)` | Combines outputs of 01, 03, 04, 05, 06, 07, 09 | Rank by severity & deadline urgency (overdue inbound, at-risk outbound, OOS, overloaded shift). |

---

### Part B — Execution Agent (Approve-Before-Write, Activities 11–30)

> Every action below uses the **Approval Gate** + **Idempotency Check** + **Warehouse `WH-01` Scope Check** + **Audit Log**.

| # | Activity | Mock System | Suggested Tool Name | DB Tables Written | Key Validations Before Preview / Save |
| :- | :--- | :--- | :--- | :--- | :--- |
| 11 | Schedule inbound dock appointment | TMS | `schedule_inbound_dock(...)` | `dock_appointments`, `deliveries` | Valid `delivery_id`, valid dock in `WH-01`, no overlapping time slot. |
| 12 | Assign unloading & goods-receipt task | WMS / Task | `assign_unloading_task(...)` | `tasks` | Valid `delivery_id` & `staff_id`; operator is active/on-shift. |
| 13 | Record goods-receipt discrepancy | WMS / ERP | `record_gr_discrepancy(...)` | `deliveries` / `discrepancies`, `tasks` | Valid `delivery_id`, `sku_id`, type in `{MISSING, EXCESS, DAMAGED}`, qty `> 0`. |
| 14 | Create quality inspection task for batch | WMS / Task | `create_qc_task(...)` | `tasks`, `inventory_batches` | Valid `batch_id` / `sku_id` in `WH-01`; assignee valid if provided. |
| 15 | Assign putaway task | WMS / Task | `assign_putaway_task(...)` | `tasks`, `bins` (reserved/planned) | Valid `sku_id`, qty `> 0`, destination `bin_id` exists in `WH-01` & has capacity. |
| 16 | Create replenishment task | WMS / Task | `create_replenishment_task(...)` | `tasks` | Source reserve bin has enough unreserved stock; target picking bin has capacity. |
| 17 | Assign cycle-count task | WMS / Task | `assign_cycle_count_task(...)` | `tasks` | Target `sku_id`, `bin_id`, or `zone` exists in `WH-01`; valid operator. |
| 18 | Raise stock adjustment request | WMS | `raise_stock_adjustment(...)` | `stock_adjustments` / `inventory_batches` | Linked to a verified discrepancy (`stock_counts`), non-zero delta, reason required. |
| 19 | Request quarantine or disposal | WMS / Task | `request_quarantine_or_disposal(...)` | `inventory_batches`, `tasks` | Valid `batch_id`, qty `<= on_hand`, reason `{DAMAGED, EXPIRED}`. |
| 20 | Create stock transfer request | WMS | `create_stock_transfer(...)` | `stock_transfers`, `tasks` | Source in `WH-01` has unreserved stock; dest bin/warehouse (`WH-01` or `WH-02`) valid & has capacity. |
| 21 | Create picking task & assign operator | WMS / OMS | `create_picking_task(...)` | `tasks`, `outbound_orders` | Valid `outbound_order_id`, unreserved stock available, valid operator. |
| 22 | Reprioritize urgent outbound order | OMS | `reprioritize_outbound_order(...)` | `outbound_orders` | Order exists in `WH-01`, not already `SHIPPED`/`CANCELLED`; valid priority level. |
| 23 | Assign packing & shipment verification | WMS / Task | `assign_packing_task(...)` | `tasks` | Order exists & is `PICKED` (or ready to pack); valid operator. |
| 24 | Schedule dispatch dock & vehicle loading | TMS / Task | `schedule_dispatch_loading(...)` | `dock_appointments`, `tasks` | Valid `outbound_order_id`/`shipment_id`, free dispatch dock slot in `WH-01`. |
| 25 | Record shipment handover | TMS / OMS | `record_shipment_handover(...)` | `shipments`, `outbound_orders` | Valid `order_id`, `carrier`, non-empty `handover_ref`; order is loaded/packed. |
| 26 | Create return inspection & restocking task | WMS / Task | `create_return_inspection_task(...)` | `tasks` | Valid `sku_id`, return reference/order, qty `> 0`, valid assignee. |
| 27 | Request shift coverage or reassign work | HR / Task | `reassign_or_cover_shift(...)` | `shifts`, `tasks` | Target `staff_id` exists and is available; task/shift exists in `WH-01`. |
| 28 | Raise maintenance or safety ticket | Service Desk | `raise_maintenance_safety_ticket(...)` | `tickets` | Valid category `{MAINTENANCE, SAFETY}`, zone/equipment in `WH-01`, priority & description. |
| 29 | Update, close, or escalate existing task | Task / Service Desk | `update_task_status(...)` | `tasks` / `tickets` | Existing `task_id`/`ticket_id`, valid status transition, notes & owner recorded. |
| 30 | Send mock daily performance summary | Messaging | `send_daily_summary(...)` | `notifications` | Uses deterministic metrics from Insights (01–09), stores recipient, timestamp & payload. |
