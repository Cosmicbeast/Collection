# Warehouse Manager Copilot (`new/`) — Architecture & D1–D21 Specification

## 1. System Overview

The `new/` Control Center pairs a non-technical **2D Digital Twin + Allotted Task Board** UI (`frontend/`) with a **FastAPI + LangGraph + SQLite** backend (`apps/`), enforcing all **21 Domain & Architecture Decisions (`D1–D21`)**:

```mermaid
flowchart LR
    UI["Streamlit Control Center (frontend/app.py)<br/>2D SVG Twin + Task Board + Plain-English Approval"] -->|"HTTP JSON"| API["FastAPI (apps/api/)<br/>/agent/chat, /hitl, /hitl/propose-task-update, /audit/*"]
    API --> LG["LangGraph (WarehouseCopilotGraph)<br/>10-Turn + Working Memory (D14)"]
    LG --> COORD["CoordinatorAgent"]
    COORD -->|"01-10 Read-Only"| INS["InsightsAgent (D2, D7, D8, D10, D11, D16, D20)"]
    COORD -->|"11-30 Actions"| EXE["ExecutionAgent"]
    EXE --> GATE["hitl_approval_gate (D4)<br/>SHA-256 Hash + Re-Validate + pending_approvals"]
    GATE -->|"Approve"| EXEC["execution_tools_node -> D3 Opt B / D6 / D9 / D17-D21"]
    EXEC --> DB[("SQLite warehouse.db<br/>zones + 1-SKU-per-bin + 24 tables")]
```

---

## 2. Key Architectural Guarantees (`D1–D21`)

- **`D1` Timezone & Clock**: `Settings.effective_now` / `effective_today` use `ZoneInfo("Asia/Kolkata")` (tests inject `DEMO_TODAY`).
- **`D2`, `D7`, `D8` Deterministic Insights**:
  - `usable = on_hand - expired/quarantined/damaged/held`, `available = usable - reserved`.
  - Centralized thresholds in `apps/helpers/config.py`: `85%` near-full, `>60d` ageing, `14d` slow-moving, `<=30d` near-expiry + separate `already_expired_batches`, `4h` outbound cutoff window, `06:00–22:00` operating hours.
  - `query_zone_capacity_utilization` counts **sellable-storage zones (`PICK`, `RESERVE`) only** (`occupied_bins` / `bin_count`) and reports non-sellable & `is_blocked` zones separately.
- **`D3 Option B` Deferred Physical Movement**: Approving `15` Putaway / `16` Replenishment creates the task (`OPEN`) with `payload_json`; closing the task (`CLOSED` via `ACT-29` or 1-click **Mark Done**) applies the physical `bins.occupied_units` & `inventory_batches` movement.
- **`D4` Hash-Bound Re-Validating HITL**: Pending previews persist in `pending_approvals` with a SHA-256 `payload_hash`. On approval, rules are re-validated against live SQLite; stale or drifted previews are refused or refreshed before execution.
- **`D6` Bidirectional `WH-02` Transfers**: Supports `WH-01 <-> WH-01`, `WH-01 -> WH-02`, and `WH-02 -> WH-01` (refusing transfers with neither end in `WH-01` and never assigning `WH-02` staff).
- **`D9–D11` Staff, Shifts & Workload**: `MORNING (06:00–14:00)` and `EVENING (14:00–22:00)` shifts (`7.0h` productive), skill/availability enforcement (overloaded = warning only), and task-type workload rates (`TASK_WORKLOAD_HOURS`).
- **`D12` & `D19` 1-SKU-per-Bin & Hybrid Putaway**: `assert_bin_single_sku` enforces 1 SKU per bin; `suggest_putaway_bin` slots to `home_pick_bin_id` first, then same-SKU or empty reserve bin.
- **`D14`, `D16`, `D17`, `D20`, `D21`**: Last 10 turns + `working_memory`, structured `proactive_suggestions` after insights, targeted `notifications` (assignee / escalation / daily summary only), `>=10%` variance `recount_recommended`, and atomic `ACT-11` dock rescheduling.
