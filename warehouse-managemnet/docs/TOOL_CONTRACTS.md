# Tool & API Contracts (Deliverable #2)

## 1. FastAPI HTTP Endpoints (`apps/api/`)

| Method & Path | Request Body | Response Body | Purpose |
| :--- | :--- | :--- | :--- |
| `GET /health` | — | `{"status": "ok"}` | Readiness check |
| `POST /agent/chat` | `{"thread_id": str, "message": str}` | `{"thread_id", "status": "completed" \| "awaiting_approval", "answer", "pending_approval"}` | Run Coordinator + specialist turn |
| `POST /hitl` | `{"thread_id": str, "approved": bool}` | `{"thread_id", "status", "answer", "pending_approval"}` | Resume paused HITL interrupt |
| `GET /audit/tasks` | `?limit=50` | `list[TaskRow]` | Inspect persisted tasks |
| `GET /audit/logs` | `?limit=50` | `list[AuditLogRow]` | Inspect read/approved/rejected/failed audit logs |
| `GET /audit/summary` | `?limit=50` | `{"tasks", "stock_requests", "dock_appointments", "gr_discrepancies", "shipments", "tickets", "notifications", "audit_logs"}` | Inspect all persisted records and audit trail |
| `GET /audit/warehouse` | — | `{"warehouse_id", "reference_date", "skus", "bins", "purchase_orders", "inventory_batches", "stock_counts", "pick_logs", "daily_volume_targets", "deliveries", "outbound_orders", "staff", "today_shifts"}` | Live WH-01 snapshot for UI KPIs and Explorer |
| `POST /audit/reset-seed` | — | `{"status": "reset", "reference_date", "skus", "staff", "bins", "warehouses"}` | Re-seed synthetic 16-day DB relative to `effective_today` |

---

## 2. Read-Only Insight Tool Contracts (`apps/agents/tools/insights_tools.py`)

All 10 tools execute via `execute_guarded_read` (`AUTO_READ` audit log) and return deterministic JSON:

| # | Tool Name | Inputs | Key Returned Fields |
| :- | :--- | :--- | :--- |
| `01` | `get_inbound_deliveries_status` | `reference_date?: str` | `overdue_count`, `open_or_overdue_count`, `deliveries[]` (`expected_at`, `status`, `sku_name`, `dock_id`) |
| `02` | `get_yesterday_volume_variance` | `reference_date?: str` | `date`, `receiving` & `dispatch` (`planned_units`, `actual_units`, `variance_units`, `variance_pct`, `status`) |
| `03` | `get_at_risk_outbound_orders` | `reference_date?: str` | `at_risk_count`, `at_risk_orders[]` (`order_id`, `sku_name`, `dispatch_deadline`, `risk_reasons[]`) |
| `04` | `get_low_or_oos_skus` | — | `low_or_oos_skus[]` (`available_qty`, `min_stock_level`, `status`), `low_picking_bins[]` (`reserve_sources[]`) |
| `05` | `get_zone_capacity_utilization` | `threshold_pct: float = 85.0` | `nearly_full_zones[]`, `zones[]` (`occupied_units`, `total_capacity`, `utilization_pct`, `status`) |
| `06` | `get_ageing_and_expiring_stock` | `expiry_days=30, ageing_days=45, reference_date?` | `near_expiry_batches[]` (`expiry_date`, `days_to_expiry`), `ageing_or_slow_batches[]` (`age_days`, `flags[]`) |
| `07` | `get_stock_count_discrepancies` | — | `discrepancy_count`, `discrepancies[]` (`expected_qty`, `counted_qty`, `variance`, `verified`) |
| `08` | `get_picking_efficiency` | `lookback_days=14, reference_date?` | `units_per_labour_hour`, `pick_accuracy_pct`, `exact_order_accuracy_pct`, `operator_breakdown[]` |
| `09` | `get_shift_workload_balance` | `reference_date?: str` | `flagged_shifts[]`, `shifts[]` (`capacity_hours`, `assigned_hours`, `utilization_pct`, `balance_status`) |
| `10` | `get_daily_priorities` | `reference_date?: str` | `priority_count`, `priorities[]` (`severity`, `rank_score`, `category`, `summary`, `recommended_action`) |
| `Lookup` | `list_warehouse_staff` | — | Active `staff[]` (`staff_id`, `name`, `role`) and `today_shifts[]` |
| `Lookup` | `lookup_persisted_records_and_audit` | `reference_id?: str, limit=15` | Lookup any `TASK/TKT/REQ/APT/DSC/SHP/NTF` ID + recent `audit_logs[]` |
| `Lookup` | `list_skus_and_bins` | — | All `skus[]`, stock balances, and `bins[]` across `WH-01`/`WH-02` |
| `Lookup` | `list_orders_batches_and_logs` | `limit=25` | `purchase_orders[]`, `inventory_batches[]`, `stock_counts[]`, `pick_logs[]` |

---

## 3. Approval-Gated Execution Tool Contracts (`apps/agents/tools/execution_registry.py`)

Every tool uses a strict Pydantic `args_schema` (`apps/agents/models/schemas.py`), pre-validates before `interrupt(ActionPreview)`, and executes via `execute_guarded_write` with `idempotency_keys` and `audit_logs`:

| # | Tool Name | Pydantic Input Schema | Returned Reference & Status |
| :- | :--- | :--- | :--- |
| `11` | `schedule_inbound_dock_tool` | `InboundDockInput(delivery_id, dock_id, slot_start, slot_end)` | `APT-xxxxxx` (`SCHEDULED`) |
| `12` | `assign_unloading_task_tool` | `UnloadingTaskInput(delivery_id, owner, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `13` | `record_gr_discrepancy_tool` | `GrDiscrepancyInput(delivery_id, sku_id, discrepancy_type, qty, notes)` | `DSC-xxxxxx` (`RECORDED`) |
| `14` | `create_qc_task_tool` | `QcTaskInput(batch_id, owner, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `15` | `assign_putaway_task_tool` | `PutawayTaskInput(sku_id, qty, dest_bin_id, owner, source_bin_id, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `16` | `create_replenishment_task_tool` | `ReplenishmentInput(sku_id, qty, source_bin_id, dest_bin_id, owner, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `17` | `assign_cycle_count_task_tool` | `CycleCountInput(owner, sku_id?, bin_id?, zone?, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `18` | `raise_stock_adjustment_tool` | `StockAdjustmentInput(count_id, reason)` | `REQ-xxxxxx` (`SUBMITTED`) |
| `19` | `request_quarantine_or_disposal_tool` | `QuarantineDisposalInput(batch_id, action_type, qty, reason)` | `REQ-xxxxxx` (`SUBMITTED`) |
| `20` | `create_stock_transfer_tool` | `StockTransferInput(sku_id, qty, source_bin_id, dest_warehouse_id, dest_bin_id, reason)` | `REQ-xxxxxx` (`SUBMITTED`) |
| `21` | `create_picking_task_tool` | `PickingTaskInput(order_id, owner, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `22` | `reprioritize_order_tool` | `ReprioritizeOrderInput(order_id, priority, reason)` | `order_id` (`priority` updated) |
| `23` | `assign_packing_task_tool` | `PackingTaskInput(order_id, owner, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `24` | `schedule_dispatch_loading_tool` | `DispatchDockInput(order_id, dock_id, slot_start, slot_end, owner, notes)` | `APT-xxxxxx` + `TASK-xxxxxx` (`SCHEDULED`) |
| `25` | `record_shipment_handover_tool` | `ShipmentHandoverInput(order_id, carrier, handover_ref)` | `SHP-xxxxxx` (`HANDED_OVER`) |
| `26` | `create_return_inspection_tool` | `ReturnInspectionInput(sku_id, qty, return_ref, owner, notes)` | `TASK-xxxxxx` (`OPEN`) |
| `27` | `reassign_or_cover_shift_tool` | `ShiftCoverageInput(owner, task_id?, shift_id?, notes)` | `TASK-xxxxxx` (`OPEN` / `REASSIGNED`) |
| `28` | `raise_maintenance_safety_ticket_tool` | `MaintenanceSafetyTicketInput(category, zone_or_equipment, description, priority, owner?)` | `TKT-xxxxxx` (`OPEN`) |
| `29` | `update_task_or_ticket_tool` | `UpdateTaskTicketInput(ref_id, status, notes, owner?)` | `TASK/TKT-xxxxxx` (updated `status`) |
| `30` | `send_daily_summary_tool` | `DailySummaryInput(recipient)` | `NTF-xxxxxx` (`SENT`) |
