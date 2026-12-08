"""Frontend configuration for Streamlit UI."""

from __future__ import annotations

from apps.helpers.config import get_settings


def get_api_base_url() -> str:
    return get_settings().api_base_url.rstrip("/")
