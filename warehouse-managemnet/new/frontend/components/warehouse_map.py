"""Interactive 2D Warehouse Floor Twin SVG renderer."""

from __future__ import annotations

import html
from typing import Any

import streamlit.components.v1 as components

CELL_W = 74
CELL_H = 60
PAD = 8
MARGIN_X = 18
MARGIN_TOP = 38


def _bin_style(bin_row: dict[str, Any]) -> tuple[str, str, str]:
    """Return (bg_color, border_color, status_label) for a bin tile."""
    cap = int(bin_row.get("capacity_units", 0))
    occ = int(bin_row.get("occupied_units", 0))
    util = (occ / cap) if cap > 0 else 0.0
    pct = int(round(util * 100))

    if int(bin_row.get("is_blocked", 0)) == 1:
        return "#475569", "#DC2626", "BLOCKED"
    if int(bin_row.get("has_quarantine", 0)) == 1:
        return "#7F1D1D", "#F87171", f"QUARANTINE ({pct}%)"
    if util >= 0.85:
        return "#EF4444", "#B91C1C", f"CRITICAL ({pct}%)"
    if util >= 0.70:
        return "#F59E0B", "#D97706", f"HIGH ({pct}%)"
    if occ == 0:
        return "#1E293B", "#64748B", "EMPTY"
    return "#10B981", "#047857", f"{pct}%"


def _grid_box(x: int, y: int, width: int, height: int) -> tuple[int, int, int, int]:
    px = MARGIN_X + x * (CELL_W + PAD)
    py = MARGIN_TOP + y * (CELL_H + PAD)
    pw = width * CELL_W + (width - 1) * PAD
    ph = height * CELL_H + (height - 1) * PAD
    return px, py, pw, ph


def build_warehouse_svg(
    wh_data: dict[str, Any],
    highlighted_bins: list[str] | None = None,
    active_tasks: list[dict[str, Any]] | None = None,
) -> tuple[str, int]:
    """Generate an interactive HTML+SVG 2D digital twin from live FastAPI warehouse state."""
    bins = [b for b in wh_data.get("bins", []) if b.get("warehouse_id") == wh_data.get("warehouse_id", "WH-01")]
    zones = wh_data.get("zones", [])
    docks = wh_data.get("docks", [])
    bin_skus = wh_data.get("bin_skus", {})
    highlight_set = set(highlighted_bins or [])

    # Count active tasks per bin for visual workload badges
    task_counts: dict[str, int] = {}
    for task in active_tasks or []:
        if task.get("status") == "CLOSED":
            continue
        for key in ("source_bin_id", "dest_bin_id"):
            bid = task.get(key)
            if bid:
                task_counts[bid] = task_counts.get(bid, 0) + 1

    svg_width = 12 * (CELL_W + PAD) + MARGIN_X * 2
    svg_height = 9 * (CELL_H + PAD) + MARGIN_TOP + 34
    shapes: list[str] = []
    centers: dict[str, tuple[float, float]] = {}

    # 1. Render blocked zones without bins (e.g. Z-HAZ Aisle 3 Maintenance Hazard)
    bin_zones = {b.get("zone") for b in bins}
    for idx, z in enumerate(zones):
        if z.get("zone_id") in bin_zones or z.get("zone_type") in {"INBOUND_DOCK", "OUTBOUND_DOCK"}:
            continue
        px, py, pw, ph = _grid_box(
            int(z.get("x", (idx % 4) * 2)),
            int(z.get("y", 3)),
            int(z.get("width", 2)),
            int(z.get("height", 1)),
        )
        is_blk = int(z.get("is_blocked", 0)) == 1
        bg = "#475569" if is_blk else "#1E293B"
        border = "#DC2626" if is_blk else "#475569"
        label = html.escape(str(z.get("zone_name", z.get("zone_id", ""))))
        sub = "MAINTENANCE BLOCKED" if is_blk else html.escape(str(z.get("zone_type", "")))
        shapes.append(
            f"""
            <g>
                <title>{label}: {sub}</title>
                <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" ry="8"
                      fill="{bg}" stroke="{border}" stroke-width="2.5" stroke-dasharray="6,4" opacity="0.95"/>
                <text x="{px + pw / 2}" y="{py + ph / 2 - 4}" font-size="13" font-weight="bold"
                      fill="#F8FAFC" text-anchor="middle">{label}</text>
                <text x="{px + pw / 2}" y="{py + ph / 2 + 14}" font-size="11" font-weight="600"
                      fill="#FCA5A5" text-anchor="middle">{sub}</text>
            </g>
            """
        )

    # 2. Render Docks (North Inbound & South Outbound)
    for idx, d in enumerate(docks):
        default_y = 0 if d.get("dock_type") == "INBOUND" else 7
        px, py, pw, ph = _grid_box(
            int(d.get("x", 1 + (idx % 2) * 4)),
            int(d.get("y", default_y)),
            int(d.get("width", 3)),
            int(d.get("height", 1)),
        )
        did = html.escape(str(d["dock_id"]))
        appts = int(d.get("active_appointments", 0))
        is_hl = d["dock_id"] in highlight_set
        border = "#38BDF8" if is_hl else ("#60A5FA" if appts > 0 else "#475569")
        dock_label = "INBOUND DOCK" if d.get("dock_type") == "INBOUND" else "OUTBOUND DOCK"
        appt_rows = d.get("appointments") or []
        appt_lines = [
            f"- {a.get('ref_id')} ({str(a.get('slot_start', ''))[11:16]}-{str(a.get('slot_end', ''))[11:16]})"
            for a in appt_rows
        ]
        appt_tip = "&#10;".join(html.escape(line) for line in appt_lines) if appt_lines else "No scheduled slots"
        appt_txt = f"{appts} scheduled" if appts else "Open Slot"
        centers[d["dock_id"]] = (px + pw / 2, py + ph / 2)
        shapes.append(
            f"""
            <g>
                <title>{did} ({dock_label})&#10;Status: {appt_txt}&#10;{appt_tip}</title>
                <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" ry="8"
                      fill="#1E293B" stroke="{border}" stroke-width="{3 if is_hl else 1.8}"/>
                <text x="{px + pw / 2}" y="{py + ph / 2 - 4}" font-size="12" font-weight="bold"
                      fill="#E2E8F0" text-anchor="middle">{did}</text>
                <text x="{px + pw / 2}" y="{py + ph / 2 + 13}" font-size="10"
                      fill="#93C5FD" text-anchor="middle">{appt_txt}</text>
            </g>
            """
        )

    # 3. Render Physical Storage Bins
    for idx, b in enumerate(bins):
        bid = str(b["bin_id"])
        px, py, pw, ph = _grid_box(
            int(b.get("x", (idx % 5) * 2)),
            int(b.get("y", 4 + (idx // 5))),
            int(b.get("width", 2)),
            int(b.get("height", 1)),
        )
        centers[bid] = (px + pw / 2, py + ph / 2)
        bg, border, status_txt = _bin_style(b)
        is_hl = bid in highlight_set
        cap = int(b.get("capacity_units", 0))
        occ = int(b.get("occupied_units", 0))
        sku_lines = [
            f"- {s['sku_name']} ({s['sku_id']}): {s['on_hand_qty']} units"
            for s in bin_skus.get(bid, [])
        ]
        sku_tip = "&#10;".join(html.escape(line) for line in sku_lines) if sku_lines else "No batched stock"
        t_cnt = task_counts.get(bid, 0)
        zone_name = html.escape(str(b.get("zone_name", b.get("zone", ""))))
        safe_bid = html.escape(bid)

        badges: list[str] = []
        if int(b.get("has_discrepancy", 0)) == 1:
            badges.append(
                f'<circle cx="{px + pw - 12}" cy="{py + 12}" r="9" fill="#FACC15" stroke="#0F172A" stroke-width="1.5"/>'
                f'<text x="{px + pw - 12}" y="{py + 16}" font-size="11" font-weight="bold" fill="#0F172A" text-anchor="middle">!</text>'
            )
        if t_cnt > 0:
            badges.append(
                f'<rect x="{px + 6}" y="{py + 6}" width="38" height="16" rx="8" fill="#0EA5E9"/>'
                f'<text x="{px + 25}" y="{py + 17}" font-size="9" font-weight="bold" fill="#FFFFFF" text-anchor="middle">{t_cnt} task</text>'
            )
        hl_ring = ""
        if is_hl:
            hl_ring = (
                f'<rect x="{px - 4}" y="{py - 4}" width="{pw + 8}" height="{ph + 8}" rx="11" ry="11" '
                f'fill="none" stroke="#38BDF8" stroke-width="3" stroke-dasharray="6,3"/>'
            )

        shapes.append(
            f"""
            <g>
                <title>{safe_bid} ({zone_name})&#10;Fill: {occ}/{cap} ({status_txt})&#10;Active tasks: {t_cnt}&#10;{sku_tip}</title>
                {hl_ring}
                <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" ry="8"
                      fill="{bg}" stroke="{border}" stroke-width="2" opacity="0.95"/>
                <text x="{px + pw / 2}" y="{py + ph / 2 - 4}" font-size="13" font-weight="bold"
                      fill="#FFFFFF" text-anchor="middle">{safe_bid}</text>
                <text x="{px + pw / 2}" y="{py + ph / 2 + 13}" font-size="10"
                      fill="#F1F5F9" text-anchor="middle">{occ}/{cap} • {status_txt}</text>
                {''.join(badges)}
            </g>
            """
        )

    # 4. Draw pending move arrow if source + dest bins are both highlighted
    flow_svg = ""
    if len(highlighted_bins or []) >= 2:
        src_c = centers.get(highlighted_bins[0])  # type: ignore[index]
        dst_c = centers.get(highlighted_bins[1])  # type: ignore[index]
        if src_c and dst_c:
            flow_svg = (
                f'<defs><marker id="move-arrow" markerWidth="10" markerHeight="10" refX="7" refY="3" orient="auto">'
                f'<path d="M0,0 L0,6 L8,3 z" fill="#38BDF8"/></marker></defs>'
                f'<line x1="{src_c[0]}" y1="{src_c[1]}" x2="{dst_c[0]}" y2="{dst_c[1]}" '
                f'stroke="#38BDF8" stroke-width="3" stroke-dasharray="6,4" marker-end="url(#move-arrow)"/>'
            )

    html_doc = f"""
    <div style="background:#0F172A;padding:14px 16px;border-radius:12px;border:1px solid #334155;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;color:#F8FAFC;margin-bottom:8px;">
            <strong style="font-size:15px;">Live Warehouse Floor Twin (WH-01)</strong>
            <div style="font-size:11px;display:flex;flex-wrap:wrap;gap:10px;">
                <span style="color:#10B981;">● Healthy</span>
                <span style="color:#F59E0B;">● High (&ge;70%)</span>
                <span style="color:#EF4444;">● Full (&ge;85%)</span>
                <span style="color:#94A3B8;">● Empty</span>
                <span style="color:#F87171;">■ Quarantine</span>
                <span style="color:#FACC15;">⚠ Discrepancy</span>
                <span style="color:#DC2626;">■ Blocked</span>
            </div>
        </div>
        <svg width="100%" viewBox="0 0 {svg_width} {svg_height}" style="display:block;">
            <text x="{MARGIN_X}" y="22" fill="#94A3B8" font-size="11" font-weight="bold">▲ NORTH: INBOUND DOCKS</text>
            <text x="{MARGIN_X}" y="{svg_height - 10}" fill="#94A3B8" font-size="11" font-weight="bold">▼ SOUTH: OUTBOUND DISPATCH</text>
            {''.join(shapes)}
            {flow_svg}
        </svg>
    </div>
    """
    return html_doc, svg_height + 64


def render_warehouse_2d_map(
    wh_data: dict[str, Any],
    highlighted_bins: list[str] | None = None,
    active_tasks: list[dict[str, Any]] | None = None,
) -> None:
    """Render the interactive 2D Floor Twin inside Streamlit."""
    html_doc, height = build_warehouse_svg(wh_data, highlighted_bins=highlighted_bins, active_tasks=active_tasks)
    components.html(html_doc, height=height, scrolling=False)
