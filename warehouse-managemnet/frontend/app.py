"""Streamlit Control Center UI: Copilot Chat, HITL Approval Cards, and Warehouse & Audit Explorer."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import Any

# `streamlit run frontend/app.py` puts frontend/ (not the project root) on sys.path,
# so make the project root importable for `from frontend...` imports.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import httpx
import pandas as pd
import streamlit as st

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
        .block-container { padding-top: 1.4rem; padding-bottom: 2rem; }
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
            padding: 1.1rem 1.3rem;
            border-radius: 12px;
            border: 1px solid rgba(128, 128, 128, 0.25);
            background: rgba(128, 128, 128, 0.05);
            margin-bottom: 1rem;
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
    with st.spinner("Coordinating WH-01 agents..."):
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
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


audit_data, wh_data, api_err = fetch_dashboard_data()

# --- Sidebar: Session Controls, Live Audit Feed & 30-Activity Cheat Sheet ---
with st.sidebar:
    st.markdown("## 🏭 WH-01 Control Panel")
    st.caption(f"Session ID: `{st.session_state.thread_id}`")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("New Chat", width="stretch"):
            st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
            st.session_state.messages = []
            st.session_state.pending_approval = None
            st.rerun()
    with col_s2:
        if st.button("Refresh", width="stretch"):
            st.rerun()
    if st.button("Reset Demo DB to Today", width="stretch"):
        try:
            call_api("POST", "/audit/reset-seed")
            st.session_state.pending_approval = None
            st.rerun()
        except Exception as exc:
            st.error(f"Reset failed: {exc}")

    st.divider()
    st.markdown("### Recent Audit Feed")
    if audit_data and audit_data.get("audit_logs"):
        badge_map = {
            "APPROVED": "🟢",
            "REJECTED": "🔴",
            "AUTO_READ": "🔵",
            "FAILED": "⚠️",
        }
        for log in audit_data["audit_logs"][:6]:
            icon = badge_map.get(log.get("decision", ""), "•")
            ref = log.get("reference_id") or "-"
            ts = str(log.get("created_at", ""))[-8:]
            st.caption(f"{icon} **{log.get('decision')}** `{log.get('tool_name')}` → `{ref}` ({ts})")
    elif api_err:
        st.warning("Backend unreachable")
    else:
        st.caption("No audit events yet.")

    st.divider()
    with st.expander("30 Supported Activities", expanded=False):
        st.markdown(
            "**Insights (`01–10`, Read-Only)**\n"
            "- `01` Inbound due/overdue today\n"
            "- `02` Yesterday receiving/dispatch variance\n"
            "- `03` Outbound orders at risk\n"
            "- `04` Low/OOS SKUs & picking bins\n"
            "- `05` Nearly-full storage zones\n"
            "- `06` Ageing / slow / near-expiry stock\n"
            "- `07` Stock-count discrepancies\n"
            "- `08` Picking efficiency & accuracy\n"
            "- `09` Understaffed / overloaded shifts\n"
            "- `10` Daily priorities\n\n"
            "**Execution (`11–30`, Approval-Gated)**\n"
            "- `11–14` Inbound dock, unload, GR disc, QC\n"
            "- `15–20` Putaway, replenish, cycle count, adj, quarantine, transfer (`WH-02`)\n"
            "- `21–26` Pick, reprioritize, pack, dispatch dock, handover, returns\n"
            "- `27–30` Shift cover, tickets, task updates, daily summary"
        )


# --- Header & Top KPI Operations Strip ---
hdr_left, hdr_right = st.columns([4, 1])
with hdr_left:
    st.title("Warehouse Manager Copilot")
    st.caption("Natural-language Insights (`01–10`) & Approval-Gated Operations (`11–30`) for Managed Hub `WH-01`")
with hdr_right:
    if audit_data and wh_data:
        st.markdown(
            f"<div style='text-align:right;padding-top:0.8rem;'><span class='status-pill pill-online'>● Online • {wh_data['reference_date']}</span></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div style='text-align:right;padding-top:0.8rem;'><span class='status-pill pill-offline'>● Backend Offline</span></div>",
            unsafe_allow_html=True,
        )

if audit_data and wh_data:
    low_skus_count = sum(
        1 for s in wh_data.get("skus", []) if int(s.get("available_qty", 0)) < int(s.get("min_stock_level", 0))
    )
    open_tasks = sum(1 for t in audit_data.get("tasks", []) if t.get("status") != "CLOSED")
    open_tickets_reqs = sum(1 for tk in audit_data.get("tickets", []) if tk.get("status") != "CLOSED") + len(
        audit_data.get("stock_requests", [])
    )
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Managed Hub", wh_data.get("warehouse_id", "WH-01"), f"{len(wh_data.get('staff', []))} Active Staff")
    k2.metric("Low / OOS SKUs", low_skus_count, f"of {len(wh_data.get('skus', []))} SKUs")
    k3.metric("Open Tasks & Tickets", open_tasks, f"{open_tickets_reqs} Tickets/Requests")
    k4.metric("Logged Audit Events", len(audit_data.get("audit_logs", [])), "100% Traceable")

tab_chat, tab_explorer = st.tabs(["💬 Copilot Chat", "📊 Warehouse & Audit Explorer"])

# --- Tab 1: Chat + Starter Hero Cards + Formatted HITL Approval Panel ---
with tab_chat:
    if not st.session_state.messages and not st.session_state.pending_approval:
        st.markdown(
            """
            <div class="hero-box">
                <strong>Welcome, Warehouse Manager.</strong> Ask any operational question across ERP/WMS/TMS/HR,
                verify any reference ID, or request a warehouse action. Every write action pauses here for your approval before saving.
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_ins, c_stk, c_act = st.columns(3)
        with c_ins:
            st.markdown("**🌅 Morning Triage**")
            if st.button("What should I address first today?", width="stretch"):
                send_chat_prompt("What should I address first today?")
                st.rerun()
            if st.button("Inbound deliveries due today", width="stretch"):
                send_chat_prompt("How many inbound deliveries are due or overdue today?")
                st.rerun()
        with c_stk:
            st.markdown("**📦 Stock & Capacity**")
            if st.button("Low picking bins & OOS SKUs", width="stretch"):
                send_chat_prompt("Which picking bins are low on stock?")
                st.rerun()
            if st.button("Storage zones nearly full", width="stretch"):
                send_chat_prompt("Which storage zones are nearly full?")
                st.rerun()
        with c_act:
            st.markdown("**⚡ Guided Actions (HITL)**")
            if st.button("Replenish SKU-02 → Ravi", width="stretch"):
                send_chat_prompt("Assign replenishment of 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02 to Ravi")
                st.rerun()
            if st.button("List staff & open tickets/tasks", width="stretch"):
                send_chat_prompt("Who are the warehouse staff and what tickets or tasks currently exist?")
                st.rerun()

    for msg in st.session_state.messages:
        avatar = "🧑‍💼" if msg["role"] == "user" else "🏭"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    if st.session_state.pending_approval:
        preview = st.session_state.pending_approval
        with st.container(border=True):
            st.markdown(
                f"<span class='approval-badge'>APPROVAL REQUIRED • {preview.get('tool_name', 'action')}</span>",
                unsafe_allow_html=True,
            )
            st.markdown(f"### {preview.get('summary', 'Review proposed action')}")
            details = preview.get("details", {})
            if details:
                detail_rows = [
                    {"Parameter": str(k).replace("_", " ").title(), "Validated Value": str(v)}
                    for k, v in details.items()
                ]
                st.dataframe(pd.DataFrame(detail_rows), width="stretch", hide_index=True)

            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Approve & Execute", type="primary", width="stretch"):
                    with st.spinner("Persisting approved action..."):
                        try:
                            res = call_api(
                                "POST",
                                "/hitl",
                                {"thread_id": st.session_state.thread_id, "approved": True},
                            )
                            st.session_state.pending_approval = res.get("pending_approval")
                            if res.get("answer"):
                                st.session_state.messages.append({"role": "assistant", "content": res["answer"]})
                        except Exception as exc:
                            st.error(f"Approval request failed: {exc}")
                    st.rerun()
            with col2:
                if st.button("❌ Reject (Keep Data Unchanged)", width="stretch"):
                    with st.spinner("Recording rejection..."):
                        try:
                            res = call_api(
                                "POST",
                                "/hitl",
                                {"thread_id": st.session_state.thread_id, "approved": False},
                            )
                            st.session_state.pending_approval = None
                            if res.get("answer"):
                                st.session_state.messages.append({"role": "assistant", "content": res["answer"]})
                        except Exception as exc:
                            st.error(f"Rejection request failed: {exc}")
                    st.rerun()

    if prompt := st.chat_input("Ask about WH-01 operations, verify a TASK/TKT ID, or request an action..."):
        send_chat_prompt(prompt)
        st.rerun()

# --- Tab 2: Warehouse & Audit Explorer ---
with tab_explorer:
    if not audit_data:
        st.error(f"Could not load audit data from backend: {api_err}")
    else:
        tasks_list = audit_data.get("tasks", [])
        reqs_list = audit_data.get("stock_requests", [])
        docks_list = audit_data.get("dock_appointments", [])
        tickets_list = audit_data.get("tickets", [])
        disc_list = audit_data.get("gr_discrepancies", [])
        ship_list = audit_data.get("shipments", [])
        notif_list = audit_data.get("notifications", [])
        logs_list = audit_data.get("audit_logs", [])

        sub_audit, sub_actions, sub_wh = st.tabs(
            [
                f"🛡️ Audit Trail ({len(logs_list)})",
                f"📋 Persisted Actions ({len(tasks_list) + len(reqs_list) + len(tickets_list)})",
                "🏭 Live Warehouse Data (WH-01)",
            ]
        )

        with sub_audit:
            f1, f2 = st.columns([1, 2])
            with f1:
                decision_filter = st.selectbox(
                    "Filter by Decision",
                    ["ALL", "APPROVED", "REJECTED", "AUTO_READ", "FAILED"],
                )
            with f2:
                search_q = st.text_input("Search tool name or reference ID", placeholder="e.g. TKT- or replenishment")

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
                    f"Summaries ({len(notif_list)})",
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
                # Visual zone capacity gauges
                bins = [b for b in wh_data.get("bins", []) if b.get("warehouse_id") == wh_data["warehouse_id"]]
                zone_totals: dict[str, list[int]] = {}
                for b in bins:
                    z = b["zone"]
                    zone_totals.setdefault(z, [0, 0])
                    zone_totals[z][0] += int(b["occupied_units"])
                    zone_totals[z][1] += int(b["capacity_units"])

                st.subheader("Storage Zone Capacity (WH-01)")
                z_cols = st.columns(max(1, len(zone_totals)))
                for idx, (zone_name, (occ, cap)) in enumerate(sorted(zone_totals.items())):
                    pct = round((occ / cap) * 100.0, 1) if cap > 0 else 0.0
                    with z_cols[idx]:
                        st.markdown(f"**{zone_name}** — `{pct}%`")
                        st.progress(min(pct / 100.0, 1.0), text=f"{occ} / {cap} units")

                st.divider()
                wh_t1, wh_t2, wh_t3, wh_t4, wh_t5, wh_t6 = st.tabs(
                    [
                        "SKUs & Batches",
                        "Bins & Zones",
                        "POs & Volume Targets",
                        "Inbound & Outbound",
                        "Counts & Pick Logs",
                        "Staff & Shifts",
                    ]
                )
                with wh_t1:
                    st.markdown("**SKUs & Stock Levels**")
                    render_table(wh_data.get("skus", []), "No SKUs found.")
                    st.markdown("**Inventory Batches & Expiry**")
                    render_table(wh_data.get("inventory_batches", []), "No inventory batches found.")
                with wh_t2:
                    render_table(wh_data.get("bins", []), "No bins found.")
                with wh_t3:
                    col_po, col_vol = st.columns(2)
                    with col_po:
                        st.markdown("**Purchase Orders (ERP)**")
                        render_table(wh_data.get("purchase_orders", []), "No purchase orders found.")
                    with col_vol:
                        st.markdown("**Daily Volume Targets**")
                        render_table(wh_data.get("daily_volume_targets", []), "No daily volume targets found.")
                with wh_t4:
                    col_in, col_out = st.columns(2)
                    with col_in:
                        st.markdown("**Inbound Deliveries (Planned vs Actual)**")
                        render_table(wh_data.get("deliveries", []), "No deliveries found.")
                    with col_out:
                        st.markdown("**Outbound Orders**")
                        render_table(wh_data.get("outbound_orders", []), "No outbound orders found.")
                with wh_t5:
                    col_cnt, col_pck = st.columns(2)
                    with col_cnt:
                        st.markdown("**Stock Counts**")
                        render_table(wh_data.get("stock_counts", []), "No stock counts found.")
                    with col_pck:
                        st.markdown("**Pick Logs & Labour Hours**")
                        render_table(wh_data.get("pick_logs", []), "No pick logs found.")
                with wh_t6:
                    st.markdown("**Warehouse Staff (Availability & Today's Workload)**")
                    render_table(wh_data.get("staff", []), "No staff found.")
                    st.markdown("**Today's Shifts**")
                    render_table(wh_data.get("today_shifts", []), "No shifts scheduled today.")
