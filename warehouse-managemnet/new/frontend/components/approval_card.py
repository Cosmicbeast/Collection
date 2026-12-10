"""Plain-English HITL Approval Card component for non-technical warehouse managers."""

from __future__ import annotations

from typing import Any, Callable

import pandas as pd
import streamlit as st


def render_approval_card(
    preview: dict[str, Any],
    on_decision: Callable[[bool], None],
) -> None:
    """Display human-friendly action summary, before/after impact, and Approve/Cancel buttons."""
    act_id = preview.get("activity_id")
    act_label = preview.get("activity_label") or str(preview.get("tool_name", "Action")).replace("_", " ").title()
    badge_title = f"Activity {act_id} • {act_label}" if act_id else act_label
    warning_note = preview.get("warning_note") or "Awaiting approval. System state remains unchanged."

    with st.container(border=True):
        st.markdown(
            f"<span class='approval-badge'>APPROVAL REQUIRED • {badge_title}</span>",
            unsafe_allow_html=True,
        )
        st.markdown(f"### {preview.get('summary', 'Review proposed floor action')}")

        impacts = preview.get("impact_summary") or []
        if impacts:
            st.markdown("**What will change on the floor:**")
            for line in impacts:
                st.markdown(f"- {line}")

        st.warning(warning_note)

        details = preview.get("details", {})
        if details:
            with st.expander("View validated reference details", expanded=False):
                detail_rows = [
                    {"Field": str(k).replace("_", " ").title(), "Value": str(v)}
                    for k, v in details.items()
                ]
                st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)

        col_ok, col_no = st.columns(2)
        with col_ok:
            if st.button("✅ Approve & Update Floor", type="primary", use_container_width=True):
                on_decision(True)
                st.rerun()
        with col_no:
            if st.button("❌ Cancel (Keep Unchanged)", use_container_width=True):
                on_decision(False)
                st.rerun()
