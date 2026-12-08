"""Streamlit UI with Copilot Chat, formatted HITL Approval Cards, and Warehouse & Audit Explorer."""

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

st.set_page_config(page_title="Warehouse Manager Copilot (WH-01)", layout="wide")

api_url = get_api_base_url()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_approval" not in st.session_state:
    st.session_state.pending_approval = None


def call_api(method: str, path: str, json_body: dict[str, Any] | None = None) -> Any:
    """Call FastAPI backend with generous timeout for live LLM turns."""
    with httpx.Client(timeout=120.0) as client:
        resp = client.request(method, f"{api_url}{path}", json=json_body)
        resp.raise_for_status()
        return resp.json()


def send_chat_prompt(prompt_text: str) -> None:
    """Send a manager prompt to /agent/chat and update session state."""
    st.session_state.messages.append({"role": "user", "content": prompt_text})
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


def fetch_audit_summary() -> tuple[dict[str, Any] | None, str | None]:
    try:
        return call_api("GET", "/audit/summary?limit=50"), None
    except Exception as exc:
        return None, str(exc)


def render_table(rows: list[dict[str, Any]], empty_msg: str) -> None:
    if not rows:
        st.info(empty_msg)
        return
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


audit_data, audit_err = fetch_audit_summary()

# --- Sidebar: Session Controls, Live Counts & Quick Prompts ---
with st.sidebar:
    st.header("WH-01 Copilot")
    st.caption(f"Session: `{st.session_state.thread_id}`")
    if st.button("New Chat Session", use_container_width=True):
        st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
        st.session_state.messages = []
        st.session_state.pending_approval = None
        st.rerun()

    st.divider()
    if audit_data:
        c1, c2 = st.columns(2)
        c1.metric("Tasks", len(audit_data.get("tasks", [])))
        c2.metric("Tickets", len(audit_data.get("tickets", [])))
        c3, c4 = st.columns(2)
        c3.metric("Requests", len(audit_data.get("stock_requests", [])))
        c4.metric("Audit Events", len(audit_data.get("audit_logs", [])))
    else:
        st.warning(f"Backend offline: {audit_err}")

    st.divider()
    st.subheader("Quick-Try Prompts")
    quick_prompts = [
        ("Daily Priorities (10)", "What should I address first today?"),
        ("Low Bins & SKUs (04)", "Which picking bins are low on stock?"),
        ("Staff & Shifts", "Who are the warehouse staff and their shifts today?"),
        ("Replenish SKU-02 (16)", "Assign replenishment of 20 units of SKU-02 from BIN-RES-01 to BIN-PK-02 to Ravi"),
        ("Safety Ticket (28)", "Raise a maintenance ticket for DOCK-IN-01 because dock leveler is leaking, priority HIGH, assign to Karan"),
    ]
    for label, qp in quick_prompts:
        if st.button(label, use_container_width=True):
            send_chat_prompt(qp)
            st.rerun()


st.title("Warehouse Manager Copilot (WH-01)")
tab_chat, tab_explorer = st.tabs(["Copilot Chat", "Warehouse & Audit Explorer"])

# --- Tab 1: Chat + Formatted HITL Preview ---
with tab_chat:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if st.session_state.pending_approval:
        preview = st.session_state.pending_approval
        with st.container(border=True):
            st.warning("Approval Required Before Writing to Warehouse System")
            st.markdown(f"**Proposed Action:** {preview.get('summary', '')}")
            details = preview.get("details", {})
            if details:
                detail_rows = [
                    {"Field": str(k).replace("_", " ").title(), "Value": str(v)}
                    for k, v in details.items()
                ]
                st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)

            col1, col2 = st.columns(2)
            with col1:
                if st.button("Approve & Execute", type="primary", use_container_width=True):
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
                if st.button("Reject (Keep Data Unchanged)", use_container_width=True):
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
    top_col1, top_col2 = st.columns([4, 1])
    with top_col1:
        st.caption("Inspect live persisted actions, immutable audit logs, and current warehouse records.")
    with top_col2:
        if st.button("Refresh Data", use_container_width=True):
            st.rerun()

    if not audit_data:
        st.error(f"Could not load audit data from backend: {audit_err}")
    else:
        sub_audit, sub_actions, sub_wh = st.tabs(
            ["Audit Trail", "Persisted Actions", "Live Warehouse Data (WH-01)"]
        )

        with sub_audit:
            st.subheader("Agent & Approval Audit Logs")
            render_table(audit_data.get("audit_logs", []), "No audit logs recorded yet.")

        with sub_actions:
            st.subheader("Tasks")
            render_table(audit_data.get("tasks", []), "No tasks persisted.")

            st.subheader("Stock Requests (Adjustment / Quarantine / Disposal / Transfer)")
            render_table(audit_data.get("stock_requests", []), "No stock requests submitted yet.")

            col_a, col_b = st.columns(2)
            with col_a:
                st.subheader("Dock Appointments")
                render_table(audit_data.get("dock_appointments", []), "No dock appointments scheduled.")
                st.subheader("GR Discrepancies")
                render_table(audit_data.get("gr_discrepancies", []), "No goods-receipt discrepancies recorded.")
            with col_b:
                st.subheader("Maintenance & Safety Tickets")
                render_table(audit_data.get("tickets", []), "No tickets raised.")
                st.subheader("Shipments & Daily Summaries")
                render_table(audit_data.get("shipments", []), "No shipment handovers recorded.")
                render_table(audit_data.get("notifications", []), "No daily summaries sent yet.")

        with sub_wh:
            try:
                wh = call_api("GET", "/audit/warehouse")
                st.caption(f"Warehouse: `{wh['warehouse_id']}` | Reference Date: `{wh['reference_date']}`")
                st.subheader("Staff & Today's Shifts")
                render_table(wh.get("staff", []), "No staff found.")
                render_table(wh.get("today_shifts", []), "No shifts scheduled today.")

                st.subheader("SKUs & Stock Levels")
                render_table(wh.get("skus", []), "No SKUs found.")

                st.subheader("Bins & Storage Zones")
                render_table(wh.get("bins", []), "No bins found.")

                col_in, col_out = st.columns(2)
                with col_in:
                    st.subheader("Recent Inbound Deliveries")
                    render_table(wh.get("deliveries", []), "No deliveries found.")
                with col_out:
                    st.subheader("Outbound Orders")
                    render_table(wh.get("outbound_orders", []), "No outbound orders found.")
            except Exception as exc:
                st.error(f"Could not load warehouse snapshot: {exc}")
