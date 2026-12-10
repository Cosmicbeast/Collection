"""Application configuration loaded from environment variables."""

from __future__ import annotations

from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings for the Warehouse Manager Copilot."""

    model_config = SettingsConfigDict(
        env_file=(str(BASE_DIR.parent / ".env"), str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: Literal["gemini", "openai", "ollama"] = "gemini"
    llm_model: str = "gemini-3.5-flash-lite"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    db_path: str = "data/warehouse.db"
    checkpoint_db_path: str = "data/checkpoints.db"

    managed_warehouse_id: str = "WH-01"
    transfer_warehouse_id: str = "WH-02"
    timezone: str = "Asia/Kolkata"
    demo_today: str = ""
    simulate_tool_failure: bool = False

    # D7, D10, D18, D20 centralized operational settings
    near_full_zone_pct: float = 85.0
    ageing_days: int = 60
    slow_moving_days: int = 14
    near_expiry_days: int = 30
    order_risk_hours: int = 4
    operating_start_hour: int = 6
    operating_end_hour: int = 22
    productive_shift_hours: float = 7.0
    discrepancy_recount_pct: float = 10.0

    api_base_url: str = "http://127.0.0.1:8000"

    @property
    def resolved_db_path(self) -> Path:
        path = Path(self.db_path)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def resolved_checkpoint_db_path(self) -> Path:
        path = Path(self.checkpoint_db_path)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def effective_now(self) -> datetime:
        """Return current warehouse-local datetime in Asia/Kolkata (or pinned DEMO_TODAY noon)."""
        tz = ZoneInfo(self.timezone)
        if self.demo_today.strip():
            d = date.fromisoformat(self.demo_today.strip())
            return datetime(d.year, d.month, d.day, 12, 0, 0, tzinfo=tz)
        return datetime.now(tz)

    @property
    def effective_today(self) -> date:
        """Return current warehouse-local date (Asia/Kolkata), injectable via DEMO_TODAY in tests."""
        if self.demo_today.strip():
            return date.fromisoformat(self.demo_today.strip())
        return datetime.now(ZoneInfo(self.timezone)).date()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
