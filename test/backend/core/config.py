"""Runtime settings for the Warehouse Manager Copilot (zero-cost Gemini/Groq defaults)."""

from __future__ import annotations

from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    warehouse_id: str = "WH-01"
    transfer_warehouse_id: str = "WH-02"
    timezone: str = "Asia/Kolkata"
    db_path: str = "data/warehouse.db"
    checkpoint_db_path: str = "data/checkpoints.db"

    max_reasoning_steps: int = 8
    model_timeout_sec: float = 30.0
    active_run_budget_sec: float = 90.0

    @property
    def resolved_db_path(self) -> Path:
        p = Path(self.db_path)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def resolved_checkpoint_db_path(self) -> Path:
        p = Path(self.checkpoint_db_path)
        return p if p.is_absolute() else BASE_DIR / p

    def now_local(self) -> datetime:
        return datetime.now(ZoneInfo(self.timezone))

    def today_local(self) -> date:
        return self.now_local().date()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
