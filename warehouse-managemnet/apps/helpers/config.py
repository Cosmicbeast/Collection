"""Application configuration loaded from environment variables."""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings for the Warehouse Manager Copilot."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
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
    demo_today: str = ""
    simulate_tool_failure: bool = False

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
    def effective_today(self) -> date:
        """Return pinned DEMO_TODAY or today's local date."""
        if self.demo_today.strip():
            return date.fromisoformat(self.demo_today.strip())
        return date.today()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
