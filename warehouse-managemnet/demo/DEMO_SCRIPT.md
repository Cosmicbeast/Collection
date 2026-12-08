# Short Demo Walkthrough & Known Limitations (Deliverable #6)

## 1. Quick Insights-to-Action Demo Flow (`http://localhost:8501`)

1. **Start Services**:
   - Terminal 1: `uv run uvicorn apps.api.app:app --reload`
   - Terminal 2: `uv run streamlit run frontend/app.py`
2. **Step 1 — Morning Triage (Insight `10`)**:
   - Ask: `What should I address first today?`
   - Expected: Ranked list citing `DEL-TODAY-1` (`OVERDUE`), `ORD-RISK-1` / `ORD-RISK-2`, `SKU-05 (Heavy Duty Packing Tape)` out of stock, overloaded `AFTERNOON` / understaffed `NIGHT` shifts, and near-expiry `BAT-018`/`BAT-019`.
3. **Step 2 — Insights Drill-Down (Insight `04`)**:
   - Ask: `Which picking bins are low on stock?`
   - Expected: Lists `BIN-PK-05`, `BIN-PK-02`, `BIN-PK-01`, `BIN-PK-03` with exact available quantities, item names, and `BIN-RES-01` reserve sources.
4. **Step 3 — Follow-Up Action With Missing Info Clarification (`16`)**:
   - Ask: `Assign replenishment for SKU-02 to Ravi`
   - Expected: Execution Agent asks for the missing quantity and source/destination bins instead of guessing.
5. **Step 4 — Preview & Rejection Integrity (`16`)**:
   - Say: `Move 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02, assign to Ravi`
   - Expected: Formatted Approval card (`Parameter` / `Validated Value`) renders with **Approve & Execute** and **Reject** buttons. Click **Reject** → confirms warehouse data is unchanged (switch to **Warehouse & Audit Explorer → Persisted Actions → Tasks** to confirm no new row; **Audit Trail** logs `REJECTED`).
6. **Step 5 — Approved Persistence & Verification (`28` or `16`)**:
   - Say: `Raise a maintenance ticket for DOCK-IN-01 because the dock leveler has a hydraulic leak, priority HIGH, assign to Karan`
   - Click **Approve & Execute** → returns Reference ID `TKT-xxxxxx` (`OPEN`) and appears under **Warehouse & Audit Explorer → Persisted Actions → Tickets** and **Sidebar → Recent Audit Feed**.

---

## 2. Known Limitations

1. **Local SQLite & Simulated Systems**: All ERP/OMS, WMS, TMS/HR, and Service Desk tools operate on local SQLite (`data/warehouse.db`), not live enterprise APIs.
2. **Requests Do Not Auto-Mutate Physical Stock (`18–20`)**: Stock adjustment (`18`), quarantine/disposal (`19`), and transfer (`20`) actions create tracked `SUBMITTED` requests in `stock_requests` rather than immediately adjusting `on_hand_qty`.
3. **Single-Warehouse Scope (`WH-01`)**: Operational actions are locked to `WH-01`; `WH-02` is permitted solely as a destination in Activity `20`.
4. **Offline Tests vs. Live LLM Latency**: Automated `pytest` checks use deterministic stub LLMs for speed and \$0 offline execution; live chat latency depends on the configured cloud/local LLM provider (tested live with `gemini-3.5-flash-lite` + `thinking_level="minimal"`).
