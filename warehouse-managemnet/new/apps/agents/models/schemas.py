"""Pydantic schemas for agent outputs, all 20 execution tool payloads, and HITL previews."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, PositiveInt


class ToolCallSpec(BaseModel):
    """Structured representation of a pending tool invocation."""

    id: str = ""
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class Delegation(BaseModel):
    """Single step in the Coordinator's execution plan."""

    agent: Literal["insights_agent", "execution_agent"]
    task: str


class CoordinatorResponse(BaseModel):
    """Structured routing decision emitted by the Coordinator agent."""

    next_agent: Literal["insights_agent", "execution_agent", "end"]
    plan: list[Delegation] = Field(default_factory=list)
    final_answer: bool = False
    answer: str = ""


class ActionPreview(BaseModel):
    """Human-readable preview presented before executing any write action."""

    approval_id: str
    tool_name: str
    activity_id: str = ""
    activity_label: str = ""
    summary: str
    impact_summary: list[str] = Field(default_factory=list)
    highlighted_bins: list[str] = Field(default_factory=list)
    warning_note: str = "Awaiting approval. System state remains unchanged."
    payload_hash: str = ""
    details: dict[str, Any]
    idempotency_key: str


# --- Inbound Actions (11-14) ---


class InboundDockInput(BaseModel):
    delivery_id: str = Field(min_length=1, description="Inbound delivery ID, e.g. DEL-TODAY-1")
    dock_id: str = Field(min_length=1, description="Inbound dock ID in WH-01, e.g. DOCK-IN-01")
    slot_start: str = Field(min_length=1, description="ISO start timestamp, e.g. 2026-12-08T10:00:00")
    slot_end: str = Field(min_length=1, description="ISO end timestamp, e.g. 2026-12-08T11:00:00")


class UnloadingTaskInput(BaseModel):
    delivery_id: str = Field(min_length=1, description="Inbound delivery ID")
    owner: str = Field(min_length=1, description="Operator staff ID or name")
    notes: str = Field(default="", description="Optional unloading notes")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class GrDiscrepancyInput(BaseModel):
    delivery_id: str = Field(min_length=1, description="Inbound delivery ID")
    sku_id: str = Field(min_length=1, description="Affected SKU ID")
    discrepancy_type: Literal["MISSING", "EXCESS", "DAMAGED"]
    qty: PositiveInt
    notes: str = Field(default="", description="Details on discrepancy")


class QcTaskInput(BaseModel):
    batch_id: str = Field(min_length=1, description="Received batch ID in WH-01, e.g. BAT-001")
    owner: str = Field(min_length=1, description="QC inspector staff ID or name")
    notes: str = Field(default="", description="Inspection focus notes")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


# --- Inventory Actions (15-20) ---


class PutawayTaskInput(BaseModel):
    sku_id: str = Field(min_length=1, description="SKU ID")
    qty: PositiveInt
    dest_bin_id: str | None = Field(default=None, description="Optional destination bin ID in WH-01 (auto-slotted if omitted)")
    owner: str = Field(min_length=1, description="Operator staff ID or name")
    source_bin_id: str = Field(default="BIN-RCV-01", description="Receiving bin ID in WH-01")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class ReplenishmentInput(BaseModel):
    sku_id: str = Field(min_length=1, description="SKU identifier, e.g. SKU-02")
    qty: PositiveInt = Field(description="Positive quantity to move to picking bin")
    source_bin_id: str = Field(min_length=1, description="Reserve bin ID in WH-01")
    dest_bin_id: str = Field(min_length=1, description="Picking bin ID in WH-01")
    owner: str = Field(min_length=1, description="Staff ID (STF-01) or staff name (e.g. Ravi)")
    notes: str = Field(default="", description="Optional operator instructions")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class CycleCountInput(BaseModel):
    owner: str = Field(min_length=1, description="Staff ID or name")
    sku_id: str | None = Field(default=None, description="Optional SKU ID to count")
    bin_id: str | None = Field(default=None, description="Optional bin ID in WH-01")
    zone: str | None = Field(default=None, description="Optional zone in WH-01")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class StockAdjustmentInput(BaseModel):
    count_id: str = Field(min_length=1, description="Verified stock count ID, e.g. CNT-001")
    reason: str = Field(min_length=1, description="Justification for adjustment")


class QuarantineDisposalInput(BaseModel):
    batch_id: str = Field(min_length=1, description="Batch ID in WH-01")
    action_type: Literal["QUARANTINE", "DISPOSAL"]
    qty: PositiveInt
    reason: str = Field(min_length=1, description="Reason (e.g. expired or damaged)")


class StockTransferInput(BaseModel):
    sku_id: str = Field(min_length=1, description="SKU ID")
    qty: PositiveInt
    source_bin_id: str = Field(min_length=1, description="Source bin ID")
    dest_warehouse_id: Literal["WH-01", "WH-02"] = Field(description="Destination warehouse (WH-01 or WH-02)")
    dest_bin_id: str = Field(min_length=1, description="Destination bin ID in dest_warehouse_id")
    source_warehouse_id: Literal["WH-01", "WH-02"] = Field(default="WH-01", description="Source warehouse (WH-01 or WH-02)")
    reason: str = Field(default="Stock balancing")


# --- Outbound Actions (21-26) ---


class PickingTaskInput(BaseModel):
    order_id: str = Field(min_length=1, description="Outbound order ID")
    owner: str = Field(min_length=1, description="Operator staff ID or name")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class ReprioritizeOrderInput(BaseModel):
    order_id: str = Field(min_length=1, description="Outbound order ID")
    priority: Literal["LOW", "NORMAL", "HIGH", "URGENT"]
    reason: str = Field(default="")


class PackingTaskInput(BaseModel):
    order_id: str = Field(min_length=1, description="Outbound order ID")
    owner: str = Field(min_length=1, description="Operator staff ID or name")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class DispatchDockInput(BaseModel):
    order_id: str = Field(min_length=1, description="Outbound order ID")
    dock_id: str = Field(min_length=1, description="Outbound dock ID in WH-01, e.g. DOCK-OUT-01")
    slot_start: str = Field(min_length=1, description="ISO start timestamp")
    slot_end: str = Field(min_length=1, description="ISO end timestamp")
    owner: str = Field(min_length=1, description="Loader staff ID or name")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class ShipmentHandoverInput(BaseModel):
    order_id: str = Field(min_length=1, description="Outbound order ID")
    carrier: str = Field(min_length=1, description="Carrier name")
    handover_ref: str = Field(min_length=1, description="Carrier manifest / handover reference number")


class ReturnInspectionInput(BaseModel):
    sku_id: str = Field(min_length=1, description="Returned SKU ID")
    qty: PositiveInt
    return_ref: str = Field(min_length=1, description="Return or order reference ID")
    owner: str = Field(min_length=1, description="Inspector staff ID or name")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


# --- Workforce, Tickets, Task Updates & Summary (27-30) ---


class ShiftCoverageInput(BaseModel):
    owner: str = Field(min_length=1, description="Available staff ID or name")
    task_id: str | None = Field(default=None, description="Existing task ID to reassign")
    shift_id: str | None = Field(default=None, description="Shift ID or shift name (e.g. SHF-N1 or NIGHT) needing coverage")
    notes: str = Field(default="")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")


class MaintenanceSafetyTicketInput(BaseModel):
    category: Literal["MAINTENANCE", "SAFETY"]
    zone_or_equipment: str = Field(min_length=1, description="WH-01 zone, bin, dock, or equipment")
    description: str = Field(min_length=1, description="Issue details")
    priority: Literal["LOW", "NORMAL", "HIGH", "URGENT"] = "HIGH"
    owner: str | None = Field(default=None, description="Optional assignee staff ID or name")
    due_date: str | None = Field(default=None, description="Optional due date YYYY-MM-DD")
    notes: str = Field(default="", description="Optional initial ticket notes")


class UpdateTaskTicketInput(BaseModel):
    ref_id: str = Field(min_length=1, description="Existing TASK-xxx or TKT-xxx ID")
    status: Literal["OPEN", "IN_PROGRESS", "ESCALATED", "CLOSED"]
    notes: str = Field(min_length=1, description="Status update notes")
    owner: str | None = Field(default=None, description="Optional updated owner staff ID or name")
    due_date: str | None = Field(default=None, description="Optional updated due date YYYY-MM-DD")


class DailySummaryInput(BaseModel):
    recipient: str = Field(default="Operations Manager", min_length=1, description="Summary recipient")
