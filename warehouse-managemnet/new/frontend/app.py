"""Streamlit Control Center UI: Live 2D Floor Twin, Allotted Task Board, Plain-English Approval & Audit Explorer."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import httpx
import pandas as pd
import streamlit as st

from frontend.components.approval_card import render_approval_card
from frontend.components.task_board import render_task_board
from frontend.components.warehouse_map import render_warehouse_2d_map
from frontend.core.config import get_api_base_url

st.set_page_config(
    page_title="Warehouse Manager Copilot • WH-01",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
        .status-pill {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            border: 1px solid rgba(128, 128, 128, 0.3);
        }
        .pill-online { background: rgba(16, 185, 129, 0.14); color: #10b981; border-color: rgba(16, 185, 129, 0.4); }
        .pill-offline { background: rgba(239, 68, 68, 0.14); color: #ef4444; border-color: rgba(239, 68, 68, 0.4); }
        .hero-box {
            padding: 0.9rem 1.1rem;
            border-radius: 10px;
            border: 1px solid rgba(128, 128, 128, 0.25);
            background: rgba(128, 128, 128, 0.05);
            margin-bottom: 0.8rem;
        }
        .approval-badge {
            display: inline-block;
            padding: 0.2rem 0.65rem;
            border-radius: 6px;
            font-size: 0.78rem;
            font-weight: 700;
            background: rgba(245, 158, 11, 0.18);
            color: #f59e0b;
            border: 1px solid rgba(245, 158, 11, 0.45);
            margin-bottom: 0.4rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

api_url = get_api_base_url()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_approval" not in st.session_state:
    st.session_state.pending_approval = None


def call_api(method: str, path: str, json_body: dict[str, Any] | None = None) -> Any:
    """Call FastAPI backend with generous timeout for live LLM turns."""
    timeout_sec = 10.0 if method.upper() == "GET" else 120.0
    with httpx.Client(timeout=timeout_sec) as client:
        resp = client.request(method, f"{api_url}{path}", json=json_body)
        resp.raise_for_status()
        return resp.json()


def send_chat_prompt(prompt_text: str) -> None:
    """Send a manager prompt to /agent/chat and update session state."""
    st.session_state.messages.append({"role": "user", "content": prompt_text})
    with st.spinner("Coordinating warehouse floor agents..."):
        try:
            res = call_api(
                "POST",
                "/agent/chat",
                {"thread_id": st.session_state.thread_id, "message": prompt_text},
            )
            if res.get("status") == "awaiting_approval":
                st.session_state.pending_approval = res.get("pending_approval")
            else:
                st.session_state.pending_approval = None
                if res.get("answer"):
                    st.session_state.messages.append({"role": "assistant", "content": res["answer"]})
        except Exception as exc:
            st.session_state.messages.append({"role": "assistant", "content": f"Error contacting backend: {exc}"})


def submit_hitl_decision(approved: bool) -> None:
    """Submit manager approval (bound to D4 payload_hash) or cancellation to /hitl."""
    label = "Updating floor database..." if approved else "Cancelling proposal..."
    pending = st.session_state.pending_approval or {}
    with st.spinner(label):
        try:
            res = call_api(
                "POST",
                "/hitl",
                {
                    "thread_id": st.session_state.thread_id,
                    "approved": approved,
                    "payload_hash": pending.get("payload_hash"),
                },
            )
            st.session_state.pending_approval = res.get("pending_approval")
            if res.get("answer"):
                st.session_state.messages.append({"role": "assistant", "content": res["answer"]})
        except Exception as exc:
            st.error(f"Decision request failed: {exc}")


def propose_task_update_direct(ref_id: str, status: str, notes: str) -> None:
    """Open an instant HITL Approval Card for a Task Board button (zero LLM calls)."""
    with st.spinner(f"Preparing {ref_id} -> {status} preview..."):
        try:
            res = call_api(
                "POST",
                "/hitl/propose-task-update",
                {
                    "thread_id": st.session_state.thread_id,
                    "ref_id": ref_id,
                    "status": status,
                    "notes": notes,
                },
            )
            st.session_state.pending_approval = res.get("pending_approval")
        except Exception as exc:
            st.error(f"Could not prepare update preview: {exc}")


def fetch_dashboard_data() -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
    try:
        summary = call_api("GET", "/audit/summary?limit=50")
        wh = call_api("GET", "/audit/warehouse")
        return summary, wh, None
    except Exception as exc:
        return None, None, str(exc)


def render_table(rows: list[dict[str, Any]], empty_msg: str) -> None:
    if not rows:
        st.info(empty_msg)
        return
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


audit_data, wh_data, api_err = fetch_dashboard_data()

# --- Sidebar: Simple Floor Controls & Recent Decisions ---
with st.sidebar:
    st.markdown("## 🏭 Floor Controls")
    st.caption(f"Warehouse: `WH-01` • Session `{st.session_state.thread_id}`")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("New Chat", use_container_width=True):
            st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
            st.session_state.messages = []
            st.session_state.pending_approval = None
            st.rerun()
    with col_s2:
        if st.button("Refresh Floor", use_container_width=True):
            st.rerun()
    if st.button("Reset Demo DB to Today", use_container_width=True):
        try:
            call_api("POST", "/audit/reset-seed")
            st.session_state.pending_approval = None
            st.rerun()
        except Exception as exc:
            st.error(f"Reset failed: {exc}")

    st.divider()
    st.markdown("### Recent Floor Decisions")
    if audit_data and audit_data.get("audit_logs"):
        badge_map = {
            "APPROVED": "🟢 Approved",
            "REJECTED": "🔴 Cancelled",
            "AUTO_READ": "🔵 Checked",
            "FAILED": "⚠️ Failed",
        }
        for log in audit_data["audit_logs"][:6]:
            label = badge_map.get(log.get("decision", ""), "•")
            ref = log.get("reference_id") or "-"
            ts = str(log.get("created_at", ""))[-8:]
            st.caption(f"{label} • `{ref}` ({ts})")
    elif api_err:
        st.warning("Backend unreachable")
    else:
        st.caption("No decisions logged yet.")

    st.divider()
    with st.expander("What You Can Ask Copilot", expanded=False):
        st.markdown(
            "- **Morning Triage**: *What needs my attention first today?*\n"
            "- **Deliveries & Orders**: *Which inbound deliveries or outbound orders are at risk?*\n"
            "- **Stock & Capacity**: *Which bins are low or nearly full?*\n"
            "- **Move & Restock**: *Move 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02 with Ravi*\n"
            "- **Safety & Tasks**: *Raise a safety ticket for Z-COLD* or *Mark TASK-000 closed*"
        )


# --- Header & Plain-English Operations Strip ---
hdr_left, hdr_right = st.columns([4, 1])
with hdr_left:
    st.title("Warehouse Manager Copilot")
    st.caption("Live 2D Floor View, Allotted Tasks & Safe Approval Copilot for WH-01")
with hdr_right:
    if audit_data and wh_data:
        st.markdown(
            f"<div style='text-align:right;padding-top:0.8rem;'><span class='status-pill pill-online'>● Live • {wh_data['reference_date']}</span></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div style='text-align:right;padding-top:0.8rem;'><span class='status-pill pill-offline'>● Backend Offline</span></div>",
            unsafe_allow_html=True,
        )

if audit_data and wh_data:
    wh_bins = [b for b in wh_data.get("bins", []) if b.get("warehouse_id") == wh_data.get("warehouse_id")]
    critical_bins = sum(
        1 for b in wh_bins if int(b.get("capacity_units", 0)) > 0 and (int(b.get("occupied_units", 0)) / int(b["capacity_units"])) >= 0.85
    )
    blocked_zones = sum(1 for z in wh_data.get("zones", []) if int(z.get("is_blocked", 0)) == 1)
    low_skus_count = sum(1 for s in wh_data.get("skus", []) if int(s.get("available_qty", 0)) < int(s.get("min_stock_level", 0)))
    disc_bins = sum(1 for b in wh_bins if int(b.get("has_discrepancy", 0)) == 1)

    all_tasks = audit_data.get("tasks", [])
    all_tickets = audit_data.get("tickets", [])
    active_work = sum(1 for x in [*all_tasks, *all_tickets] if x.get("status") != "CLOSED")
    done_work = sum(1 for x in [*all_tasks, *all_tickets] if x.get("status") == "CLOSED")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Floor Health", f"{critical_bins} Full Bins", f"{blocked_zones} Blocked Zone(s)")
    k2.metric("Attention Needed", f"{low_skus_count} Low SKUs", f"{disc_bins} Count Mismatch(es)")
    k3.metric("Active Floor Tasks", active_work, f"{len(audit_data.get('stock_requests', []))} Stock Requests")
    k4.metric("Completed Today", done_work, f"{len(wh_data.get('staff', []))} Staff Active")


tab_floor, tab_records = st.tabs(["🏭 Live Floor & Copilot", "📋 Full Records & Audit Trail"])

# --- Tab 1: Front-and-Center Non-Tech Control Center ---
with tab_floor:
    col_floor, col_copilot = st.columns([1.25, 0.95], gap="large")

    with col_floor:
        if wh_data and audit_data:
            highlighted = (st.session_state.pending_approval or {}).get("highlighted_bins", [])
            render_warehouse_2d_map(
                wh_data,
                highlighted_bins=highlighted,
                active_tasks=audit_data.get("tasks", []),
            )
            st.divider()
            render_task_board(
                audit_data,
                pending_approval=st.session_state.pending_approval,
                on_task_action=propose_task_update_direct,
            )
        else:
            st.info(f"Start the FastAPI backend to display the Live 2D Floor Twin and Task Board. ({api_err or 'Offline'})")

    with col_copilot:
        st.subheader("Manager Copilot")
        if st.session_state.pending_approval:
            render_approval_card(st.session_state.pending_approval, on_decision=submit_hitl_decision)

        if not st.session_state.messages and not st.session_state.pending_approval:
            st.markdown(
                """
                <div class="hero-box">
                    <strong>Ask in plain English.</strong> Check deliveries, low stock, or staff workload, or assign work on the floor.
                    Nothing changes on the warehouse floor until you review and click <strong>Approve</strong>.
                </div>
                """,
                unsafe_allow_html=True,
            )
            q1, q2 = st.columns(2)
            with q1:
                if st.button("🌅 What needs attention first?", use_container_width=True):
                    send_chat_prompt("What should I address first today?")
                    st.rerun()
                if st.button("📦 Check low picking bins", use_container_width=True):
                    send_chat_prompt("Which picking bins are low on stock?")
                    st.rerun()
            with q2:
                if st.button("🚚 Inbound & at-risk orders", use_container_width=True):
                    send_chat_prompt("How many inbound deliveries are due or overdue today and which outbound orders are at risk?")
                    st.rerun()
                if st.button("⚡ Restock SKU-02 (Ravi)", use_container_width=True):
                    send_chat_prompt("Assign replenishment of 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02 to Ravi")
                    st.rerun()

        for msg in st.session_state.messages:
            avatar = "🧑‍💼" if msg["role"] == "user" else "🏭"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])

        if prompt := st.chat_input("Type a question or assign a task (e.g. Move 20 of SKU-02 to BIN-PK-02 with Ravi)..."):
            send_chat_prompt(prompt)
            st.rerun()


# --- Tab 2: Detailed Tables & Immutable Audit Trail ---
with tab_records:
    if not audit_data:
        st.error(f"Could not load warehouse records from backend: {api_err}")
    else:
        logs_list = audit_data.get("audit_logs", [])
        tasks_list = audit_data.get("tasks", [])
        reqs_list = audit_data.get("stock_requests", [])
        docks_list = audit_data.get("dock_appointments", [])
        tickets_list = audit_data.get("tickets", [])
        disc_list = audit_data.get("gr_discrepancies", [])
        ship_list = audit_data.get("shipments", [])
        notif_list = audit_data.get("notifications", [])

        sub_audit, sub_actions, sub_wh = st.tabs(
            [
                f"🛡️ Audit Trail ({len(logs_list)})",
                f"📋 All Tasks, Tickets & Docks ({len(tasks_list) + len(reqs_list) + len(tickets_list)})",
                "📦 Raw Warehouse Tables",
            ]
        )

        with sub_audit:
            f1, f2 = st.columns([1, 2])
            with f1:
                decision_filter = st.selectbox("Filter by Decision", ["ALL", "APPROVED", "REJECTED", "AUTO_READ", "FAILED"])
            with f2:
                search_q = st.text_input("Search tool name or reference ID", placeholder="e.g. TASK- or TKT-")

            filtered_logs = logs_list
            if decision_filter != "ALL":
                filtered_logs = [l for l in filtered_logs if l.get("decision") == decision_filter]
            if search_q.strip():
                q_low = search_q.strip().lower()
                filtered_logs = [
                    l
                    for l in filtered_logs
                    if q_low in str(l.get("tool_name", "")).lower()
                    or q_low in str(l.get("reference_id", "")).lower()
                    or q_low in str(l.get("input_json", "")).lower()
                ]
            render_table(filtered_logs, "No audit logs match the current filter.")

        with sub_actions:
            t_tab, r_tab, d_tab, tk_tab, ds_tab, al_tab = st.tabs(
                [
                    f"Tasks ({len(tasks_list)})",
                    f"Stock Requests ({len(reqs_list)})",
                    f"Docks ({len(docks_list)})",
                    f"Tickets ({len(tickets_list)})",
                    f"Discrepancies & Shipments ({len(disc_list) + len(ship_list)})",
                    f"Daily Summaries ({len(notif_list)})",
                ]
            )
            with t_tab:
                render_table(tasks_list, "No tasks persisted.")
            with r_tab:
                render_table(reqs_list, "No stock requests submitted yet.")
            with d_tab:
                render_table(docks_list, "No dock appointments scheduled.")
            with tk_tab:
                render_table(tickets_list, "No maintenance or safety tickets raised.")
            with ds_tab:
                st.markdown("**Goods-Receipt Discrepancies**")
                render_table(disc_list, "No goods-receipt discrepancies recorded.")
                st.markdown("**Shipment Handovers**")
                render_table(ship_list, "No shipment handovers recorded.")
            with al_tab:
                render_table(notif_list, "No daily summaries sent yet.")

        with sub_wh:
            if not wh_data:
                st.error(f"Could not load warehouse snapshot: {api_err}")
            else:
                wh_t1, wh_t2, wh_t3, wh_t4, wh_t5, wh_t6 = st.tabs(
                    ["SKUs & Batches", "Bins & Zones", "POs & Targets", "Inbound & Outbound", "Counts & Picks", "Staff & Shifts"]
                )
                with wh_t1:
                    render_table(wh_data.get("skus", []), "No SKUs found.")
                    render_table(wh_data.get("inventory_batches", []), "No inventory batches found.")
                with wh_t2:
                    render_table(wh_data.get("bins", []), "No bins found.")
                    render_table(wh_data.get("zones", []), "No zones found.")
                with wh_t3:
                    render_table(wh_data.get("purchase_orders", []), "No purchase orders found.")
                    render_table(wh_data.get("daily_volume_targets", []), "No daily volume targets found.")
                with wh_t4:
                    render_table(wh_data.get("deliveries", []), "No deliveries found.")
                    render_table(wh_data.get("outbound_orders", []), "No outbound orders found.")
                with wh_t5:
                    render_table(wh_data.get("stock_counts", []), "No stock counts found.")
                    render_table(wh_data.get("pick_logs", []), "No pick logs found.")
                with wh_t6:
                    render_table(wh_data.get("staff", []), "No staff found.")
                    render_table(wh_data.get("today_shifts", []), "No shifts scheduled today.")
