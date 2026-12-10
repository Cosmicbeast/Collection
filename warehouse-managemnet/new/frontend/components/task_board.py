"""Plain-English Active Task & Ticket Board for non-technical warehouse managers."""

from __future__ import annotations

from typing import Any, Callable

import streamlit as st

TASK_TYPE_LABELS: dict[str, str] = {
    "UNLOAD_GR": "Unload Inbound Delivery",
    "QUALITY_INSPECTION": "Quality Inspection",
    "PUTAWAY": "Put Away Stock",
    "REPLENISHMENT": "Restock Pick Bin",
    "CYCLE_COUNT": "Stock Count Check",
    "PICKING": "Pick Customer Order",
    "PACKING_VERIFICATION": "Pack & Verify Order",
    "DISPATCH_LOADING": "Load Outbound Truck",
    "RETURN_INSPECTION_RESTOCK": "Inspect & Restock Return",
    "SHIFT_COVERAGE": "Cover Staff Shift",
}

STATUS_BADGE: dict[str, tuple[str, float, str]] = {
    "OPEN": ("🟡 Assigned (Not Started)", 0.30, "Approved ✓ → Assigned → In Progress → Done"),
    "IN_PROGRESS": ("🔵 In Progress", 0.65, "Approved ✓ → Assigned ✓ → In Progress → Done"),
    "ESCALATED": ("🟠 Escalated (Needs Attention)", 0.65, "Approved ✓ → Assigned ✓ → Escalated → Done"),
    "CLOSED": ("🟢 Completed", 1.00, "Approved ✓ → Assigned ✓ → In Progress ✓ → Done ✓"),
}


def render_task_board(
    audit_data: dict[str, Any],
    pending_approval: dict[str, Any] | None,
    on_task_action: Callable[[str, str, str], None],
) -> None:
    """Render visual task workflow counts and readable per-task progress cards."""
    tasks = audit_data.get("tasks", [])
    tickets = audit_data.get("tickets", [])
    requests = audit_data.get("stock_requests", [])

    all_work = [*tasks, *tickets]
    pending_cnt = 1 if pending_approval else 0
    open_cnt = sum(1 for item in all_work if item.get("status") == "OPEN")
    prog_cnt = sum(1 for item in all_work if item.get("status") in {"IN_PROGRESS", "ESCALATED"})
    done_cnt = sum(1 for item in all_work if item.get("status") == "CLOSED")

    st.markdown("### Allotted Tasks & Floor Progress")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("1. Needs Approval", pending_cnt)
    s2.metric("2. Assigned (Open)", open_cnt)
    s3.metric("3. In Progress", prog_cnt)
    s4.metric("4. Completed", done_cnt)

    filter_choice = st.radio(
        "Filter Floor Work",
        ["Active Work", "Completed", "Requests & Tickets", "All"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if filter_choice == "Requests & Tickets":
        if not tickets and not requests:
            st.info("No maintenance tickets or stock requests recorded yet.")
        for tk in tickets:
            _render_ticket_card(tk, on_task_action)
        for req in requests:
            with st.container(border=True):
                st.markdown(f"**{req.get('request_type', 'REQUEST').title()} Request** • `{req.get('request_id')}`")
                sku_txt = req.get("sku_name") or req.get("sku_id") or "-"
                st.caption(
                    f"{req.get('qty', '')} units of **{sku_txt}** | "
                    f"From `{req.get('source_bin_id') or '-'}` → `{req.get('dest_bin_id') or req.get('dest_warehouse_id') or '-'}` | "
                    f"Reason: {req.get('reason', '-')}"
                )
        return

    visible_tasks = []
    for t in tasks:
        st_code = t.get("status", "OPEN")
        if filter_choice == "Active Work" and st_code == "CLOSED":
            continue
        if filter_choice == "Completed" and st_code != "CLOSED":
            continue
        visible_tasks.append(t)

    visible_tickets = []
    for tk in tickets:
        st_code = tk.get("status", "OPEN")
        if filter_choice == "Active Work" and st_code == "CLOSED":
            continue
        if filter_choice == "Completed" and st_code != "CLOSED":
            continue
        visible_tickets.append(tk)

    if not visible_tasks and not visible_tickets:
        st.info("No tasks match this view. Ask the Copilot on the right to assign new floor work.")
        return

    for tk in visible_tickets:
        _render_ticket_card(tk, on_task_action)

    for t in visible_tasks:
        tid = t.get("task_id", "")
        status_code = t.get("status", "OPEN")
        badge_txt, pct, step_caption = STATUS_BADGE.get(status_code, (status_code, 0.25, ""))
        title = TASK_TYPE_LABELS.get(str(t.get("task_type", "")), str(t.get("task_type", "Task")).replace("_", " ").title())

        with st.container(border=True):
            top_l, top_r = st.columns([2.2, 1.1])
            with top_l:
                st.markdown(f"**{title}** (`{tid}`)")
            with top_r:
                st.caption(f"**{badge_txt}** • Priority: `{t.get('priority', 'NORMAL')}`")

            if t.get("description"):
                st.write(t["description"])

            meta_parts: list[str] = []
            owner = t.get("owner_name") or "Unassigned"
            role = f" ({str(t['owner_role']).replace('_', ' ').title()})" if t.get("owner_role") else ""
            meta_parts.append(f"**Assigned to:** {owner}{role}")
            if t.get("source_bin_id") or t.get("dest_bin_id"):
                src = t.get("source_bin_id") or "-"
                dst = t.get("dest_bin_id") or "-"
                meta_parts.append(f"**Route:** `{src}` → `{dst}`")
            if t.get("sku_id"):
                sku_disp = f"{t['sku_name']} ({t['sku_id']})" if t.get("sku_name") else t["sku_id"]
                qty_disp = f" • {t['qty']} {t.get('sku_unit') or 'units'}" if t.get("qty") else ""
                meta_parts.append(f"**Item:** {sku_disp}{qty_disp}")
            if t.get("due_date"):
                meta_parts.append(f"**Due:** {t['due_date']}")
            st.caption("  |  ".join(meta_parts))

            st.progress(pct, text=step_caption)
            if t.get("task_type") in {"PUTAWAY", "REPLENISHMENT"} and status_code != "CLOSED":
                st.caption("ℹ Completing this task will apply the physical bin & stock movement (D3).")

            if status_code != "CLOSED":
                b1, b2, b3 = st.columns(3)
                if status_code == "OPEN" and b1.button("▶ Start Work", key=f"start_{tid}", use_container_width=True):
                    on_task_action(tid, "IN_PROGRESS", "Work started on warehouse floor")
                    st.rerun()
                if b2.button("✅ Mark Done", key=f"close_{tid}", use_container_width=True):
                    on_task_action(tid, "CLOSED", "Completed and verified on floor")
                    st.rerun()
                if status_code != "ESCALATED" and b3.button("⚠ Escalate", key=f"esc_{tid}", use_container_width=True):
                    on_task_action(tid, "ESCALATED", "Escalated for supervisor review")
                    st.rerun()


def _render_ticket_card(tk: dict[str, Any], on_task_action: Callable[[str, str, str], None]) -> None:
    tk_id = tk.get("ticket_id", "")
    status_code = tk.get("status", "OPEN")
    badge_txt, pct, step_caption = STATUS_BADGE.get(status_code, (status_code, 0.25, ""))

    with st.container(border=True):
        top_l, top_r = st.columns([2.2, 1.1])
        with top_l:
            st.markdown(f"**🚧 {tk.get('category', 'SAFETY').title()} Ticket — {tk.get('zone_or_equipment', '')}** (`{tk_id}`)")
        with top_r:
            st.caption(f"**{badge_txt}** • `{tk.get('priority', 'HIGH')}`")
        st.write(tk.get("description", ""))
        owner = tk.get("owner_name") or "Unassigned"
        st.caption(f"**Owner:** {owner}  |  **Due:** {tk.get('due_date') or '-'}  |  **Notes:** {tk.get('notes') or '-'}")
        st.progress(pct, text=step_caption)

        if status_code != "CLOSED":
            c1, c2 = st.columns(2)
            if status_code == "OPEN" and c1.button("▶ Start Repair", key=f"start_{tk_id}", use_container_width=True):
                on_task_action(tk_id, "IN_PROGRESS", "Technician dispatched")
                st.rerun()
            if c2.button("✅ Resolve & Unblock", key=f"close_{tk_id}", use_container_width=True):
                on_task_action(tk_id, "CLOSED", "Issue resolved and area verified safe")
                st.rerun()
