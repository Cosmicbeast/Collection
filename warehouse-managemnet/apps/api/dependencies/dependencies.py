"""FastAPI dependency container managing database seeding and graph lifecycle."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from apps.agents.graph import WarehouseCopilotGraph
from apps.helpers.config import get_settings
from apps.helpers.llm_client import create_chat_model
from apps.services.stores.sqlite_db.seed import ensure_database_current


@dataclass
class AppDependencies:
    graph: WarehouseCopilotGraph


@lru_cache(maxsize=1)
def get_app_dependencies() -> AppDependencies:
    """Ensure SQLite schema/seed matches effective_today and build the LangGraph workflow."""
    settings = get_settings()
    ensure_database_current(settings.resolved_db_path)

    llm = create_chat_model(settings)
    graph = WarehouseCopilotGraph(llm=llm, checkpoint_db_path=settings.resolved_checkpoint_db_path)
    return AppDependencies(graph=graph)
