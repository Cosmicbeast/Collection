"""Offline Streamlit AppTest verification for frontend/app.py."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "frontend" / "app.py"


def test_streamlit_ui_renders_cleanly_offline() -> None:
    """Verify the Streamlit UI loads with zero uncaught exceptions even when API is offline."""
    at = AppTest.from_file(str(APP_PATH)).run(timeout=15)
    assert len(at.exception) == 0
    assert any("Warehouse Manager Copilot" in t.value for t in at.title)
