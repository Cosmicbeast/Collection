# Test Results & Coverage Report (Deliverable #4)

## 1. Automated Test Execution Summary

- **Command**: `uv run pytest -v`
- **Observed Result**: **28 passed in 8.36s** across 4 test suites (`tests/test_slice1.py`, `tests/test_insights.py`, `tests/test_execution_all.py`, `tests/test_ui.py`) using isolated SQLite databases, deterministic stub LLMs, and headless Streamlit `AppTest` (including all 30 activities, compound Coordinator combining, WH-01/WH-02 scope, lookup tools, and `/audit/warehouse`).
- **Live End-to-End Gemini Verification (`gemini-3.5-flash-lite` on `http://127.0.0.1:8000`)**:
  - `POST /agent/chat` (`Activity 05` — *"Which storage zones are nearly full?"*) → `200 OK` (`Z-RES` at `89.38%`, `715/800` units).
  - `POST /agent/chat` (`Activity 10` — *"What should I address first today?"*) → `200 OK` (exact `2026-12-08` overdue inbound, at-risk outbound, OOS SKU names).
  - `POST /agent/chat` + `POST /hitl` (`Activity 28` — maintenance ticket for `DOCK-IN-01`) → `awaiting_approval` → approved → `TKT-F58BED` (`OPEN`) persisted in SQLite & retrieved via `GET /audit/summary`.

---

## 2. Coverage Matrix — All 30 Mandatory Activities

| Activity | Test Function(s) | Status |
| :--- | :--- | :---: |
| `01` Inbound deliveries due/overdue | `test_01_inbound_deliveries_due_or_overdue_today`, `test_graph_routes_all_10_insights` | **PASSED** |
| `02` Yesterday receiving/dispatch variance | `test_02_yesterday_volume_variance`, `test_graph_routes_all_10_insights` | **PASSED** |
| `03` Outbound orders at risk | `test_03_at_risk_outbound_orders`, `test_graph_routes_all_10_insights` | **PASSED** |
| `04` Low/OOS SKUs & low picking bins | `test_04_low_or_oos_skus`, `test_activity_04_deterministic_low_and_oos` | **PASSED** |
| `05` Nearly-full storage zones | `test_05_zone_capacity_excludes_wh02` + live Gemini check | **PASSED** |
| `06` Ageing, slow-moving & near-expiry | `test_06_ageing_slow_moving_and_near_expiry`, `test_graph_routes_all_10_insights` | **PASSED** |
| `07` Stock-count discrepancies | `test_07_stock_count_discrepancies`, `test_graph_routes_all_10_insights` | **PASSED** |
| `08` Picking efficiency & accuracy | `test_08_picking_efficiency_and_accuracy`, `test_graph_routes_all_10_insights` | **PASSED** |
| `09` Understaffed / overloaded shifts | `test_09_shift_workload_balance`, `test_graph_routes_all_10_insights` | **PASSED** |
| `10` Today's daily priorities | `test_10_daily_priorities_and_audit_logs` + live Gemini check | **PASSED** |
| `11` Schedule inbound dock appointment | `test_11_to_14_inbound_actions_and_validations` (incl. overlap & duplicate booking rejection) | **PASSED** |
| `12` Assign unloading & GR task | `test_11_to_14_inbound_actions_and_validations` | **PASSED** |
| `13` Record GR discrepancy | `test_11_to_14_inbound_actions_and_validations` | **PASSED** |
| `14` Create QC inspection task | `test_11_to_14_inbound_actions_and_validations` | **PASSED** |
| `15` Assign putaway task | `test_15_to_20_inventory_actions_and_wh02_transfer_scope` | **PASSED** |
| `16` Create replenishment task | `test_activity_16_validation_and_wh01_scope`, `test_full_graph_insight_missing_reject_and_approve` | **PASSED** |
| `17` Assign cycle-count task | `test_15_to_20_inventory_actions_and_wh02_transfer_scope` | **PASSED** |
| `18` Raise stock adjustment request | `test_15_to_20_inventory_actions_and_wh02_transfer_scope` (incl. unverified block) | **PASSED** |
| `19` Request quarantine/disposal | `test_15_to_20_inventory_actions_and_wh02_transfer_scope` (incl. unreserved stock protection) | **PASSED** |
| `20` Create stock transfer request | `test_15_to_20_inventory_actions_and_wh02_transfer_scope` (WH-01 bin-to-bin OK, WH-02 dest OK, WH-02 source blocked) | **PASSED** |
| `21` Create outbound picking task | `test_21_to_26_outbound_actions` (OOS `ORD-RISK-1` blocked, `ORD-RISK-2` created) | **PASSED** |
| `22` Reprioritize outbound order | `test_21_to_26_outbound_actions` | **PASSED** |
| `23` Assign packing & verification task | `test_21_to_26_outbound_actions` | **PASSED** |
| `24` Schedule dispatch dock & loading | `test_21_to_26_outbound_actions` | **PASSED** |
| `25` Record shipment handover | `test_21_to_26_outbound_actions` | **PASSED** |
| `26` Return inspection & restocking | `test_21_to_26_outbound_actions` | **PASSED** |
| `27` Shift coverage / reassign work | `test_27_to_30_ops_desk_and_summary` (shift ID & name, availability & overload guards) | **PASSED** |
| `28` Maintenance / safety ticket | `test_27_to_30_ops_desk_and_summary`, `test_hitl_universal_gate_reject_duplicate_and_tool_failure` + live Gemini | **PASSED** |
| `29` Update / close / escalate task/ticket | `test_27_to_30_ops_desk_and_summary` (updates `notes`/`due_date`, keeps ticket `description` intact) | **PASSED** |
| `30` Send mock daily summary | `test_27_to_30_ops_desk_and_summary`, `test_audit_summary_endpoint` | **PASSED** |

---

## 3. Mandatory Failure & Edge-Case Scenarios (§8)

| Scenario | Verified Behavior | Test Function |
| :--- | :--- | :--- |
| **Missing Data** | Execution Agent asks for missing quantity/bins instead of guessing; `0` DB writes | `test_full_graph_insight_missing_reject_and_approve` |
| **Denied Approval** | Business tables (`tasks`, `tickets`) stay unchanged; `audit_logs` records `REJECTED`; chat history stays valid | `test_full_graph_insight_missing_reject_and_approve`, `test_hitl_universal_gate_reject_duplicate_and_tool_failure` |
| **Tool Failure** | `SIMULATE_TOOL_FAILURE=true` returns `status="ERROR", persisted=False`, logs `FAILED`, never claims success | `test_guardrails_idempotency_and_simulated_failure`, `test_hitl_universal_gate_reject_duplicate_and_tool_failure` |
| **Duplicate Request** | Replaying the same `idempotency_key` returns cached Reference ID (`idempotent_replay=True`) with `1` DB row | `test_guardrails_idempotency_and_simulated_failure` |
| **Compound Multi-Agent** | Coordinator routes to `InsightsAgent` then `ExecutionAgent`, pauses for HITL, and combines both outputs on approval | `test_coordinator_combines_insights_and_execution_in_one_request` |
| **Control Center UI** | Streamlit `AppTest` renders upgraded Chat + HITL card + Warehouse & Audit Explorer with `0` exceptions | `test_streamlit_ui_renders_cleanly_offline` |
