"""Streamlit chat UI with HITL Approve/Reject controls and live SQLite audit inspector."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

# `streamlit run frontend/app.py` puts frontend/ (not the project root) on sys.path,
# so make the project root importable for `from frontend...` imports.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import httpx
import streamlit as st

from frontend.core.config import get_api_base_url

st.set_page_config(page_title="Warehouse Manager Copilot", layout="wide")
st.title("Warehouse Manager Copilot (WH-01)")

api_url = get_api_base_url()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_approval" not in st.session_state:
    st.session_state.pending_approval = None


def call_api(method: str, path: str, json_body: dict | None = None) -> dict:
    with httpx.Client(timeout=120.0) as client:
        resp = client.request(method, f"{api_url}{path}", json=json_body)
        resp.raise_for_status()
        return resp.json()


with st.sidebar:
    st.subheader("Session & Verification")
    st.caption(f"Thread ID: `{st.session_state.thread_id}`")
    if st.button("New Session"):
        st.session_state.thread_id = f"mgr-{uuid.uuid4().hex[:8]}"
        st.session_state.messages = []
        st.session_state.pending_approval = None
        st.rerun()

    st.divider()
    st.subheader("Persisted Tasks (SQLite)")
    try:
        tasks = call_api("GET", "/audit/tasks?limit=10")
        if tasks:
            for t in tasks:
                qty_txt = f" x{t['qty']}" if t.get("qty") else ""
                sku_txt = t.get("sku_id") or t.get("ref_id") or "-"
                st.markdown(f"- **{t['task_id']}** `{t['task_type']}` ({t['status']}) — {sku_txt}{qty_txt} → `{t.get('owner_staff_id') or '-'}`")
        else:
            st.caption("No tasks yet.")
    except Exception as exc:
        st.warning(f"API offline or unreachable: {exc}")

    st.divider()
    st.subheader("Requests, Docks, Tickets & Alerts")
    try:
        summary = call_api("GET", "/audit/summary?limit=5")
        for req in summary.get("stock_requests", []):
            st.caption(f"[REQ] {req['request_id']} {req['request_type']} {req['sku_id']} x{req['qty']} ({req['status']})")
        for apt in summary.get("dock_appointments", []):
            st.caption(f"[DOCK] {apt['appointment_id']} {apt['dock_id']} → {apt['ref_id']} ({apt['status']})")
        for tkt in summary.get("tickets", []):
            st.caption(f"[TKT] {tkt['ticket_id']} {tkt['category']} {tkt['zone_or_equipment']} ({tkt['status']})")
        for ntf in summary.get("notifications", []):
            st.caption(f"[ALERT] {ntf['notification_id']} → {ntf['recipient']} ({ntf['sent_at']})")
    except Exception:
        pass

    st.divider()
    st.subheader("Recent Audit Logs")
    try:
        logs = call_api("GET", "/audit/logs?limit=8")
        for log in logs:
            st.caption(f"[{log['decision']}] {log['tool_name']} → {log['status']} ({log.get('reference_id') or '-'})")
    except Exception:
        pass


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if st.session_state.pending_approval:
    preview = st.session_state.pending_approval
    with st.container(border=True):
        st.warning("Approval Required Before Writing to Warehouse System")
        st.markdown(f"**Proposed Action:** {preview.get('summary', '')}")
        st.json(preview.get("details", {}))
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

if prompt := st.chat_input("Ask about WH-01 or request an action (e.g., 'Which picking bins are low on stock?')"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        res = call_api(
            "POST",
            "/agent/chat",
            {"thread_id": st.session_state.thread_id, "message": prompt},
        )
        if res.get("status") == "awaiting_approval":
            st.session_state.pending_approval = res.get("pending_approval")
        else:
            st.session_state.pending_approval = None
            if res.get("answer"):
                st.session_state.messages.append({"role": "assistant", "content": res["answer"]})
    except Exception as exc:
        st.session_state.messages.append({"role": "assistant", "content": f"Error contacting backend: {exc}"})

    st.rerun()
