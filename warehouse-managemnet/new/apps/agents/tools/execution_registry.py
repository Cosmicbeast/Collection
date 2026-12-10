"""Central execution tool registry uniting Activities 11-30 for ExecutionAgent and HITL Gate."""

from __future__ import annotations

from typing import Any

from apps.agents.tools.inbound_tools import INBOUND_PREVIEWS, INBOUND_RUNNERS, INBOUND_TOOLS
from apps.agents.tools.inventory_tools import INVENTORY_PREVIEWS, INVENTORY_RUNNERS, INVENTORY_TOOLS
from apps.agents.tools.ops_desk_tools import OPS_DESK_PREVIEWS, OPS_DESK_RUNNERS, OPS_DESK_TOOLS
from apps.agents.tools.outbound_tools import OUTBOUND_PREVIEWS, OUTBOUND_RUNNERS, OUTBOUND_TOOLS

ALL_EXECUTION_TOOLS = [
    *INBOUND_TOOLS,
    *INVENTORY_TOOLS,
    *OUTBOUND_TOOLS,
    *OPS_DESK_TOOLS,
]

ALL_PREVIEW_VALIDATORS = {
    **INBOUND_PREVIEWS,
    **INVENTORY_PREVIEWS,
    **OUTBOUND_PREVIEWS,
    **OPS_DESK_PREVIEWS,
}

ALL_GUARDED_RUNNERS = {
    **INBOUND_RUNNERS,
    **INVENTORY_RUNNERS,
    **OUTBOUND_RUNNERS,
    **OPS_DESK_RUNNERS,
}

ACTIVITY_METADATA: dict[str, tuple[str, str]] = {
    "schedule_inbound_dock_tool": ("11", "Schedule Inbound Dock"),
    "assign_unloading_task_tool": ("12", "Assign Unloading & Goods Receipt"),
    "record_gr_discrepancy_tool": ("13", "Record Goods-Receipt Discrepancy"),
    "create_qc_task_tool": ("14", "Assign Quality Inspection"),
    "assign_putaway_task_tool": ("15", "Assign Putaway Task"),
    "create_replenishment_task_tool": ("16", "Stock Replenishment"),
    "assign_cycle_count_task_tool": ("17", "Assign Cycle Count"),
    "raise_stock_adjustment_tool": ("18", "Stock Adjustment"),
    "request_quarantine_or_disposal_tool": ("19", "Quarantine or Disposal"),
    "create_stock_transfer_tool": ("20", "Stock Transfer"),
    "create_picking_task_tool": ("21", "Assign Outbound Picking"),
    "reprioritize_order_tool": ("22", "Reprioritize Outbound Order"),
    "assign_packing_task_tool": ("23", "Assign Packing & Verification"),
    "schedule_dispatch_loading_tool": ("24", "Schedule Dispatch Dock & Loading"),
    "record_shipment_handover_tool": ("25", "Record Shipment Handover"),
    "create_return_inspection_tool": ("26", "Return Inspection & Restocking"),
    "reassign_or_cover_shift_tool": ("27", "Shift Coverage Assignment"),
    "raise_maintenance_safety_ticket_tool": ("28", "Maintenance / Safety Ticket"),
    "update_task_or_ticket_tool": ("29", "Update Task or Ticket Status"),
    "send_daily_summary_tool": ("30", "Send Daily Summary"),
}


def build_preview_presentation(
    tool_name: str,
    validated: dict[str, Any],
) -> tuple[str, str, list[str], list[str]]:
    """Return (activity_id, activity_label, impact_summary, highlighted_bins) for non-tech HITL UI."""
    activity_id, activity_label = ACTIVITY_METADATA.get(tool_name, ("", tool_name.replace("_", " ").title()))
    impacts: list[str] = []
    bins: list[str] = []

    for key in ("source_bin_id", "dest_bin_id", "bin_id", "dock_id"):
        val = validated.get(key)
        if isinstance(val, str) and val and val not in bins:
            bins.append(val)

    sku_label = (
        f"{validated['sku_name']} ({validated['sku_id']})"
        if validated.get("sku_name") and validated.get("sku_id")
        else validated.get("sku_id") or ""
    )
    qty = validated.get("qty")
    unit = validated.get("unit", "units")

    if validated.get("source_bin_id") and validated.get("dest_bin_id") and qty:
        dest_wh = f" [{validated['dest_warehouse_id']}]" if validated.get("dest_warehouse_id") else ""
        impacts.append(
            f"Move {qty} {unit} of {sku_label} from {validated['source_bin_id']} -> {validated['dest_bin_id']}{dest_wh}"
        )
        if "dest_free_capacity_before" in validated:
            before_free = int(validated["dest_free_capacity_before"])
            impacts.append(
                f"Destination {validated['dest_bin_id']} free capacity: {before_free} -> {before_free - int(qty)} units"
            )
    elif "variance" in validated and validated.get("bin_id"):
        impacts.append(
            f"Adjust {sku_label} in {validated['bin_id']} by {int(validated['variance']):+d} {unit} and clear discrepancy badge"
        )
    elif validated.get("action_type") in {"QUARANTINE", "DISPOSAL"} and qty:
        if validated["action_type"] == "QUARANTINE":
            if "BIN-QRN-01" not in bins:
                bins.append("BIN-QRN-01")
            impacts.append(f"Move {qty} {unit} of {sku_label} from {validated.get('bin_id')} -> BIN-QRN-01 (Quarantine)")
        else:
            impacts.append(f"Dispose {qty} {unit} of {sku_label} from {validated.get('bin_id')}")
    elif validated.get("record_type") and validated.get("new_status"):
        impacts.append(
            f"Update {validated['record_type'].title()} {validated.get('ref_id')}: {validated.get('old_status')} -> {validated['new_status']}"
        )
    elif validated.get("zone_or_equipment"):
        impacts.append(
            f"Lock affected zone for {validated['zone_or_equipment']} ({validated.get('category', 'SAFETY')}, {validated.get('priority', 'HIGH')})"
        )
    elif validated.get("dock_id") and validated.get("slot_start"):
        ref = validated.get("delivery_id") or validated.get("order_id") or ""
        impacts.append(f"Book {validated['dock_id']} for {ref} ({validated['slot_start']} to {validated.get('slot_end')})")
    elif validated.get("order_id") and validated.get("carrier"):
        impacts.append(f"Hand over {validated['order_id']} ({sku_label}, {qty} {unit}) to {validated['carrier']}")
    elif validated.get("order_id") and validated.get("new_priority"):
        impacts.append(
            f"Change {validated['order_id']} priority: {validated.get('old_priority')} -> {validated['new_priority']}"
        )
    elif validated.get("shift_name"):
        impacts.append(f"Assign {validated.get('owner_name')} to cover {validated['shift_name']} shift ({validated.get('shift_id')})")
    elif validated.get("recipient"):
        impacts.append(f"Send daily operational summary to {validated['recipient']}")
    elif sku_label and qty:
        impacts.append(f"Affect {qty} {unit} of {sku_label}")

    if validated.get("owner_name") and not any(str(validated["owner_name"]) in line for line in impacts):
        impacts.append(f"Assigned to: {validated['owner_name']}")

    return activity_id, activity_label, impacts, bins
