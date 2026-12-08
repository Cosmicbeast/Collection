# Database Schema & ER Diagram Blueprint — Warehouse Manager Copilot

> **Status**: Blueprint (Design Only — No application code until blueprint is approved)  
> **Database Engine**: Local SQLite (`warehouse.db` for domain/audit data; `checkpoints.db` managed by LangGraph `SqliteSaver` for paused HITL threads).

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    WAREHOUSES ||--o{ BINS : contains
    WAREHOUSES ||--o{ DOCKS : has
    SKUS ||--o{ INVENTORY_BATCHES : stocked_as
    BINS ||--o{ INVENTORY_BATCHES : stores
    SKUS ||--o{ PURCHASE_ORDERS : ordered_in
    PURCHASE_ORDERS ||--o{ DELIVERIES : fulfilled_by
    DOCKS ||--o{ DOCK_APPOINTMENTS : booked_at
    DELIVERIES ||--o{ DOCK_APPOINTMENTS : schedules_inbound
    DELIVERIES ||--o{ GR_DISCREPANCIES : reports
    SKUS ||--o{ GR_DISCREPANCIES : affects
    SKUS ||--o{ OUTBOUND_ORDERS : requested_in
    OUTBOUND_ORDERS ||--o{ PICK_LOGS : picked_via
    STAFF ||--o{ PICK_LOGS : performs
    OUTBOUND_ORDERS ||--o{ SHIPMENTS : dispatched_as
    OUTBOUND_ORDERS ||--o{ DOCK_APPOINTMENTS : schedules_dispatch
    SKUS ||--o{ STOCK_COUNTS : counted_in
    BINS ||--o{ STOCK_COUNTS : audited_at
    SKUS ||--o{ STOCK_REQUESTS : targets
    STAFF ||--o{ SHIFTS : assigned_to
    STAFF ||--o{ TASKS : owns
    STAFF ||--o{ TICKETS : assigned_to

    WAREHOUSES {
        string warehouse_id PK
        string name
        boolean is_managed
    }
    BINS {
        string bin_id PK
        string warehouse_id FK
        string zone
        string bin_type
        int capacity_units
        int occupied_units
    }
    DOCKS {
        string dock_id PK
        string warehouse_id FK
        string dock_type
    }
    SKUS {
        string sku_id PK
        string name
        int min_stock_level
        string unit
    }
    INVENTORY_BATCHES {
        string batch_id PK
        string sku_id FK
        string bin_id FK
        int on_hand_qty
        int reserved_qty
        date received_date
        date expiry_date
        string qc_status
    }
    PURCHASE_ORDERS {
        string po_id PK
        string sku_id FK
        int ordered_qty
        date due_date
        string status
    }
    DELIVERIES {
        string delivery_id PK
        string po_id FK
        string carrier
        datetime expected_at
        datetime actual_at
        string status
    }
    GR_DISCREPANCIES {
        string discrepancy_id PK
        string delivery_id FK
        string sku_id FK
        string discrepancy_type
        int qty
        string notes
        datetime created_at
    }
    OUTBOUND_ORDERS {
        string order_id PK
        string sku_id FK
        int ordered_qty
        datetime dispatch_deadline
        string priority
        string status
    }
    PICK_LOGS {
        string pick_id PK
        string order_id FK
        string staff_id FK
        int picked_qty
        int expected_qty
        float labour_hours
        datetime picked_at
    }
    SHIPMENTS {
        string shipment_id PK
        string order_id FK
        string carrier
        string handover_ref
        datetime dispatched_at
        string status
    }
    DOCK_APPOINTMENTS {
        string appointment_id PK
        string dock_id FK
        string ref_type
        string ref_id
        datetime slot_start
        datetime slot_end
        string status
    }
    STOCK_COUNTS {
        string count_id PK
        string sku_id FK
        string bin_id FK
        int expected_qty
        int counted_qty
        date counted_at
        boolean verified
    }
    STOCK_REQUESTS {
        string request_id PK
        string request_type
        string sku_id FK
        string batch_id
        string source_bin_id
        string dest_warehouse_id
        string dest_bin_id
        int qty
        string reason
        string status
        datetime created_at
    }
    DAILY_VOLUME_TARGETS {
        date target_date PK
        int planned_receiving_units
        int planned_dispatch_units
    }
    STAFF {
        string staff_id PK
        string name
        string role
        boolean active
        string availability
    }
    SHIFTS {
        string shift_id PK
        string staff_id FK
        date shift_date
        string shift_name
        float capacity_hours
        float assigned_hours
        string status
    }
    TASKS {
        string task_id PK
        string task_type
        string ref_id
        string sku_id
        string source_bin_id
        string dest_bin_id
        int qty
        string description
        string owner_staff_id FK
        string priority
        date due_date
        string status
        string notes
        datetime created_at
        datetime updated_at
    }
    TICKETS {
        string ticket_id PK
        string category
        string zone_or_equipment
        string priority
        string description
        string owner_staff_id FK
        date due_date
        string status
        string notes
        datetime created_at
        datetime updated_at
    }
    NOTIFICATIONS {
        string notification_id PK
        string recipient
        string subject
        string payload_json
        datetime sent_at
    }
    IDEMPOTENCY_KEYS {
        string idempotency_key PK
        string reference_id
        string response_json
        datetime created_at
    }
    AUDIT_LOGS {
        string log_id PK
        string trace_id
        string agent_name
        string tool_name
        string input_json
        string decision
        string status
        string reference_id
        datetime created_at
    }
```

---

## 2. Tables by Simulated Domain (§5 Alignment)

| Simulated System | Tables |
| :--- | :--- |
| **ERP / OMS** | `PURCHASE_ORDERS`, `OUTBOUND_ORDERS`, `DAILY_VOLUME_TARGETS` |
| **WMS** | `WAREHOUSES`, `BINS`, `SKUS`, `INVENTORY_BATCHES`, `GR_DISCREPANCIES`, `PICK_LOGS`, `STOCK_COUNTS`, `STOCK_REQUESTS` |
| **TMS / HR** | `DELIVERIES`, `DOCKS`, `DOCK_APPOINTMENTS`, `SHIPMENTS`, `STAFF`, `SHIFTS` |
| **Task / Service Desk / Messaging** | `TASKS`, `TICKETS`, `NOTIFICATIONS` |
| **Safety / Engineering (§6)** | `IDEMPOTENCY_KEYS`, `AUDIT_LOGS` *(plus `checkpoints.db` for LangGraph state)* |

---

## 3. Synthetic Seed Strategy (`DEMO_TODAY` Relative Dates)

To ensure "today" (`01`, `10`), "yesterday" (`02`), and "14+ days" (`06`, `08`) never break when evaluated later, `seed.py` computes all dates relative to `DEMO_TODAY` (defaulting to the current local date when seeded, or pinned via `.env`):
- **Warehouses**: `WH-01` (`is_managed = true`, multiple zones `Z-RCV`, `Z-PICK`, `Z-RES`, `Z-COLD` with picking/reserve bins and inbound/outbound docks) + `WH-02` (`is_managed = false`, transfer partner location only).
- **SKUs & Batches**: `20` SKUs (within required `15–30`) across batches with varied `received_date`, `expiry_date`, `on_hand_qty`, `reserved_qty`, and `min_stock_level`.
- **Activity Window**: `16` days (`DEMO_TODAY - 15` through `DEMO_TODAY + 1`, exceeding the `14+` day requirement) of deliveries, receipts, picks, dispatches, and `DAILY_VOLUME_TARGETS`.
- **Staff**: `8` staff members (within required `5–10`) across Morning/Afternoon/Night shifts with roles (`OPERATOR`, `QC_INSPECTOR`, `SUPERVISOR`, `MAINTENANCE`).
- **Guaranteed Exceptions**:
  1. `2` inbound deliveries due today (`1` `OVERDUE`, `1` `SCHEDULED`).
  2. Yesterday's receiving/dispatch actuals intentionally below/above `DAILY_VOLUME_TARGETS` (clear variance).
  3. `2` outbound orders at risk (`1` unpicked near deadline, `1` short on available stock / missing dock slot).
  4. `3` SKUs out of stock or below `min_stock_level` (including low picking bins).
  5. `1` storage zone (`Z-RES`) at `>= 88%` bin capacity.
  6. `2` batches nearing expiry (`<= 14 days`) + `2` slow-moving/ageing batches (`received_date > 45 days`, zero recent picks).
  7. `2` verified/unverified `STOCK_COUNTS` rows with non-zero discrepancy (`counted_qty != expected_qty`).
  8. `1` overloaded shift (`assigned_hours > capacity_hours`) and `1` understaffed shift.

---

## 4. Core Business Formulas & 30-Activity Traceability

### Deterministic Formulas (Computed in Python/SQL, Never by LLM)
- **Available Stock**: `available_qty = sum(on_hand_qty - reserved_qty)` across active non-quarantined batches in `WH-01`.
- **Zone Utilization %**: `occupied_units / capacity_units * 100` (flagged `NEARLY_FULL` when `>= 85%`).
- **Yesterday Variance**: `variance = actual_units - planned_units`, `variance_pct = (variance / planned_units) * 100`.
- **Picking Efficiency**: `units_per_labour_hour = sum(picked_qty) / sum(labour_hours)`; `pick_accuracy_pct = (1 - sum(abs(expected_qty - picked_qty)) / sum(expected_qty)) * 100` (or exact-line accuracy).

### Activity-to-Table Matrix

| Activity | Tables Read | Tables Written (Approved Only) | Key Rule / Output |
| :--- | :--- | :--- | :--- |
| **01** Inbound due/overdue today | `DELIVERIES`, `PURCHASE_ORDERS` | — | Expected time vs `now`, status (`OVERDUE` / `DUE_TODAY`) |
| **02** Yesterday receiving/dispatch vs plan | `DAILY_VOLUME_TARGETS`, `DELIVERIES`, `SHIPMENTS` | — | Actual vs planned + signed variance |
| **03** At-risk outbound orders | `OUTBOUND_ORDERS`, `INVENTORY_BATCHES`, `PICK_LOGS`, `DOCK_APPOINTMENTS` | — | Deadline proximity + stock/pick/dock blocker reason |
| **04** OOS / below-min SKUs | `SKUS`, `INVENTORY_BATCHES`, `BINS` | — | `available_qty == 0` or `< min_stock_level` |
| **05** Nearly-full zones | `BINS` | — | Occupied vs total capacity per zone (`>= 85%`) |
| **06** Ageing / slow-moving / expiring | `INVENTORY_BATCHES`, `PICK_LOGS`, `SKUS` | — | Expiry window, age in days, recent pick count |
| **07** Stock-count discrepancies | `STOCK_COUNTS`, `SKUS`, `BINS` | — | `expected_qty`, `counted_qty`, variance |
| **08** Picking efficiency | `PICK_LOGS` | — | Units/labour hour + pick accuracy % |
| **09** Understaffed / overloaded shifts | `SHIFTS`, `STAFF`, `TASKS`, `OUTBOUND_ORDERS` | — | Workload hours vs available shift capacity |
| **10** Today's priorities | Combines `01, 03, 04, 05, 06, 07, 09` | — | Severity-ranked action list |
| **11** Schedule inbound dock slot | `DELIVERIES`, `DOCKS`, `DOCK_APPOINTMENTS` | `DOCK_APPOINTMENTS`, `DELIVERIES` | `WH-01` inbound dock, no slot overlap |
| **12** Assign unloading & GR task | `DELIVERIES`, `STAFF` | `TASKS` | `task_type = UNLOAD_GR` |
| **13** Record GR discrepancy | `DELIVERIES`, `SKUS` | `GR_DISCREPANCIES`, `TASKS` | Type in `{MISSING, EXCESS, DAMAGED}`, `qty > 0` |
| **14** Create batch QC task | `INVENTORY_BATCHES`, `STAFF` | `TASKS`, `INVENTORY_BATCHES` | `task_type = QUALITY_INSPECTION` |
| **15** Assign putaway task | `SKUS`, `BINS`, `STAFF` | `TASKS` | Dest bin in `WH-01` with `free_capacity >= qty` |
| **16** Create replenishment task | `SKUS`, `BINS`, `INVENTORY_BATCHES`, `STAFF` | `TASKS` | Source reserve stock `>= qty` & picking bin capacity `>= qty` |
| **17** Assign cycle-count task | `SKUS`, `BINS`, `STAFF` | `TASKS` | Valid SKU/bin/zone in `WH-01` |
| **18** Raise stock adjustment request | `STOCK_COUNTS`, `SKUS` | `STOCK_REQUESTS` (`ADJUSTMENT`) | Requires verified discrepancy; creates tracked request |
| **19** Request quarantine/disposal | `INVENTORY_BATCHES`, `SKUS` | `STOCK_REQUESTS` (`QUARANTINE`/`DISPOSAL`), `TASKS` | `qty <= on_hand_qty`; tracked request + review task |
| **20** Create stock transfer request | `BINS`, `WAREHOUSES`, `INVENTORY_BATCHES` | `STOCK_REQUESTS` (`TRANSFER`), `TASKS` | Source in `WH-01`; dest bin/warehouse (`WH-01` or `WH-02`) valid |
| **21** Create picking task & assign | `OUTBOUND_ORDERS`, `INVENTORY_BATCHES`, `STAFF` | `TASKS`, `OUTBOUND_ORDERS` | Sufficient available stock in `WH-01` |
| **22** Reprioritize outbound order | `OUTBOUND_ORDERS` | `OUTBOUND_ORDERS` | Order not `SHIPPED`/`CANCELLED`; valid priority |
| **23** Assign packing & verification task | `OUTBOUND_ORDERS`, `STAFF` | `TASKS` | Order picked/ready to pack |
| **24** Schedule dispatch dock & loading | `OUTBOUND_ORDERS`, `DOCKS`, `DOCK_APPOINTMENTS`, `STAFF` | `DOCK_APPOINTMENTS`, `TASKS` | Free dispatch dock slot in `WH-01` |
| **25** Record shipment handover | `OUTBOUND_ORDERS`, `SHIPMENTS` | `SHIPMENTS`, `OUTBOUND_ORDERS` | Carrier + non-empty `handover_ref` required |
| **26** Create return inspection & restock | `SKUS`, `OUTBOUND_ORDERS`, `STAFF` | `TASKS` | `task_type = RETURN_INSPECTION_RESTOCK`, `qty > 0` |
| **27** Request shift coverage / reassign | `SHIFTS`, `TASKS`, `STAFF` | `SHIFTS`, `TASKS` | Target operator active and available |
| **28** Raise maintenance / safety ticket | `BINS`, `DOCKS`, `STAFF` | `TICKETS` | Category `{MAINTENANCE, SAFETY}`, zone/equipment in `WH-01` |
| **29** Update, close or escalate task | `TASKS`, `TICKETS`, `STAFF` | `TASKS` / `TICKETS` | Valid status transition + notes + owner |
| **30** Send mock daily summary | Read insights `01–09` | `NOTIFICATIONS` | Deterministic metrics payload stored with timestamp |
