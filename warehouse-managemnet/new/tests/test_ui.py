"""Offline Streamlit AppTest and 2D Twin SVG verification for frontend/app.py."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from streamlit.testing.v1 import AppTest

from frontend.components.warehouse_map import build_warehouse_svg

APP_PATH = Path(__file__).resolve().parents[1] / "frontend" / "app.py"


def test_streamlit_ui_renders_cleanly_offline(monkeypatch: Any) -> None:
    """Verify the Streamlit UI loads with zero uncaught exceptions even when API is offline."""
    from apps.helpers.config import get_settings

    monkeypatch.setenv("API_BASE_URL", "http://127.0.0.1:59999")
    get_settings.cache_clear()
    try:
        at = AppTest.from_file(str(APP_PATH)).run(timeout=15)
        assert len(at.exception) == 0
        assert any("Warehouse Manager Copilot" in t.value for t in at.title)
    finally:
        get_settings.cache_clear()


def test_warehouse_2d_svg_renders_flags_and_highlights() -> None:
    """Verify the 2D Floor Twin SVG renders blocked zones, badges, SKU tooltips, and move arrows."""
    sample_wh: dict[str, Any] = {
        "warehouse_id": "WH-01",
        "zones": [
            {
                "zone_id": "Z-HAZ",
                "zone_name": "Aisle 3 Maintenance Hazard",
                "zone_type": "HAZARD",
                "x": 5,
                "y": 3,
                "width": 4,
                "height": 1,
                "is_blocked": 1,
            }
        ],
        "docks": [
            {"dock_id": "DOCK-IN-01", "dock_type": "INBOUND", "x": 1, "y": 0, "width": 3, "height": 1, "active_appointments": 1}
        ],
        "bins": [
            {
                "bin_id": "BIN-RES-01",
                "warehouse_id": "WH-01",
                "zone": "Z-RES",
                "zone_name": "Bulk Reserve Racks",
                "capacity_units": 400,
                "occupied_units": 360,
                "x": 4,
                "y": 2,
                "width": 2,
                "height": 1,
                "has_discrepancy": 0,
                "has_quarantine": 0,
                "is_blocked": 0,
            },
            {
                "bin_id": "BIN-PK-01",
                "warehouse_id": "WH-01",
                "zone": "Z-PICK",
                "zone_name": "Fast-Pick Faces",
                "capacity_units": 100,
                "occupied_units": 12,
                "x": 0,
                "y": 5,
                "width": 2,
                "height": 1,
                "has_discrepancy": 1,
                "has_quarantine": 0,
                "is_blocked": 0,
            },
            {
                "bin_id": "BIN-QRN-01",
                "warehouse_id": "WH-01",
                "zone": "Z-QRN",
                "zone_name": "Quarantine Cage",
                "capacity_units": 150,
                "occupied_units": 10,
                "x": 1,
                "y": 3,
                "width": 3,
                "height": 1,
                "has_discrepancy": 0,
                "has_quarantine": 1,
                "is_blocked": 0,
            },
        ],
        "bin_skus": {
            "BIN-PK-01": [{"sku_id": "SKU-01", "sku_name": "Barcode Scanner <Pro>", "on_hand_qty": 12}]
        },
    }
    svg_html, height = build_warehouse_svg(
        sample_wh,
        highlighted_bins=["BIN-RES-01", "BIN-PK-01"],
        active_tasks=[{"status": "OPEN", "source_bin_id": "BIN-RES-01", "dest_bin_id": "BIN-PK-01"}],
    )
    assert height > 500
    assert "Aisle 3 Maintenance Hazard" in svg_html
    assert "MAINTENANCE BLOCKED" in svg_html
    assert "QUARANTINE" in svg_html
    assert "Barcode Scanner &lt;Pro&gt;" in svg_html
    assert 'marker-end="url(#move-arrow)"' in svg_html
    assert ">!<" in svg_html


def test_streamlit_ui_renders_task_board_and_approval_card_online(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Verify online Control Center renders KPI strip, Active Task Board, and plain-English Approval Card."""
    from datetime import date

    from fastapi.testclient import TestClient

    from apps.api.app import app
    from apps.helpers.config import get_settings
    from apps.services.stores.sqlite_db.seed import seed_database

    db_path = tmp_path / "warehouse.db"
    monkeypatch.setenv("DB_PATH", str(db_path))
    monkeypatch.setenv("DEMO_TODAY", "2026-12-08")
    get_settings.cache_clear()
    seed_database(db_path=db_path, reference_today=date(2026, 12, 8))

    client = TestClient(app)
    wh_payload = client.get("/audit/warehouse").json()
    summary_payload = client.get("/audit/summary").json()

    class MockResp:
        def __init__(self, data: Any) -> None:
            self._data = data

        def raise_for_status(self) -> None:
            return None

        def json(self) -> Any:
            return self._data

    class MockClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def __enter__(self) -> "MockClient":
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def request(self, method: str, url: str, json: Any = None) -> MockResp:
            if url.endswith("/audit/warehouse"):
                return MockResp(wh_payload)
            if "/audit/summary" in url:
                return MockResp(summary_payload)
            raise AssertionError(f"Unexpected URL {url}")

    import httpx

    monkeypatch.setattr(httpx, "Client", MockClient)
    try:
        at = AppTest.from_file(str(APP_PATH))
        at.session_state["pending_approval"] = {
            "approval_id": "APR-TEST1",
            "tool_name": "create_replenishment_task_tool",
            "activity_id": "16",
            "activity_label": "Stock Replenishment",
            "summary": "Move 20 rolls of SKU-02 to BIN-PK-02",
            "impact_summary": ["Move 20 rolls of Thermal Label Roll 4x6 (SKU-02) from BIN-RES-01 -> BIN-PK-02"],
            "highlighted_bins": ["BIN-RES-01", "BIN-PK-02"],
            "warning_note": "Awaiting approval. System state remains unchanged.",
            "details": {"sku_id": "SKU-02", "qty": 20},
            "idempotency_key": "k1",
        }
        at.run(timeout=15)

        assert len(at.exception) == 0
        md_text = "\n".join(m.value for m in at.markdown)
        assert "Allotted Tasks & Floor Progress" in md_text
        assert "TASK-000" in md_text
        assert "Activity 16" in md_text
        warn_text = "\n".join(w.value for w in at.warning)
        assert "Awaiting approval. System state remains unchanged." in warn_text
    finally:
        get_settings.cache_clear()
