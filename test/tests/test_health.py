"""Slice 0 baseline health & settings smoke test."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.app import app
from backend.core.config import get_settings


def test_health_and_settings() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

    settings = get_settings()
    assert settings.timezone == "Asia/Kolkata"
    assert settings.warehouse_id == "WH-01"
