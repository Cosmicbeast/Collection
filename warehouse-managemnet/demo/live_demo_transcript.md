# Live Insights-to-Action & Compound Demo Transcript

Verified end-to-end against live FastAPI (`http://127.0.0.1:8000`) with `gemini-3.5-flash-lite`.

---

## Flow A — Multi-Turn Insights-to-Action & Missing-Slot Guard (`thread_id: demo-clean-run-1`)

### 1. Read-Only Insight (Activity `04`)
**Manager:** `Which picking bins are low on stock?`

**Copilot (`completed`):**
> Here are the low picking bins identified in warehouse WH-01:
> 1. Bin `BIN-PK-05` (Zone: `Z-PICK`) — `SKU-05 (Heavy Duty Packing Tape)` — Picking Available Quantity: `0` rolls (Out of stock; minimum stock level is `60`) — Free Bin Capacity: `120` rolls — Reserve Sources: None available
> 2. Bin `BIN-PK-02` (Zone: `Z-PICK`) — `SKU-02 (Thermal Label Roll 4x6)` — Picking Available Quantity: `6` rolls (min `50`) — Reserve Sources: `BIN-RES-01`...

### 2. Missing-Detail Follow-Up Guard (Activity `16`)
**Manager:** `Assign replenishment for SKU-02 to Ravi`

**Copilot (`completed`, NO premature write or guessed quantity):**
> To complete the replenishment task for **SKU-02** assigned to **Ravi**, how many units would you like to move, and which source reserve bin and destination picking bin should be used?
>
> *(Note: We see `BIN-RES-01` as a reserve source and `BIN-PK-02` as the picking bin for SKU-02 in the previous stock data—please confirm if these are correct, along with the quantity.)*

### 3. Preview & Rejection Integrity (Activity `16`)
**Manager:** `Move 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02, assign to Ravi`

**Copilot (`awaiting_approval`):**
> **Preview:** Create replenishment task: move 20 rolls of SKU-02 (Thermal Label Roll 4x6) from BIN-RES-01 to BIN-PK-02, assigned to Ravi Kumar (STF-01).

**Manager Action:** `Reject` (`POST /hitl` with `approved: false`)  
**Copilot (`completed`):** `Action rejected by manager. All warehouse business data remains unchanged.`

### 4. Approve & Persist (Activity `16`)
**Manager:** `Move 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02, assign to Ravi`  
**Manager Action:** `Approve & Execute` (`POST /hitl` with `approved: true`)

**Copilot (`completed`):**
> The replenishment task has been successfully created.
> - **Reference ID:** `TASK-FD9481`
> - **Status:** `OPEN`
> - **Details:** Moving 20 units of `SKU-02` from reserve bin `BIN-RES-01` to picking bin `BIN-PK-02`, assigned to Ravi (`STF-01`).

---

## Flow B — Compound Request Combining Insights & Execution (`thread_id: demo-compound-run-2`)

**Manager:** `Check which storage zones are nearly full and raise a maintenance ticket for DOCK-IN-01 for dock leveler inspection, priority HIGH, assign to Karan`

**Turn 1 Response (`awaiting_approval`):**
> Coordinator executes `InsightsAgent` (`get_zone_capacity_utilization`) first, then delegates to `ExecutionAgent` (`raise_maintenance_safety_ticket_tool`), pausing at the HITL gate:
> - **Preview:** `Raise MAINTENANCE ticket (HIGH) for DOCK-IN-01 [Owner: Karan Singh]: Dock leveler inspection requested by manager`

**Manager Action:** `Approve & Execute` (`POST /hitl` with `approved: true`)

**Turn 2 Response (`completed` — combined by Coordinator):**
> **Storage Zone Capacity Analysis:**
> - Zone `Z-RES` (Reserve Storage) is currently `NEARLY_FULL` at `89.38%` utilization (`715 / 800` occupied units, `85` free units, `2` bins).
> - All other zones (`Z-COLD`, `Z-PICK`, `Z-RCV`, `Z-QRN`) are operating at normal status (ranging from `6.67%` to `55.00%` utilization).
>
> **Maintenance Ticket Status:**
> - A maintenance ticket has been successfully created for `DOCK-IN-01` dock leveler inspection.
> - **Reference ID:** `TKT-77DFEC`
> - **Priority:** `HIGH`
> - **Status:** `OPEN`
> - **Assigned to:** Karan (`STF-07`)
> - **Created at:** `2026-12-09T00:22:09`
