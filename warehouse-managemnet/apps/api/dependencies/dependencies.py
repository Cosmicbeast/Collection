"""FastAPI dependency container managing database seeding and graph lifecycle."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from apps.agents.graph import WarehouseCopilotGraph
from apps.helpers.config import get_settings
from apps.helpers.llm_client import create_chat_model
from apps.services.stores.sqlite_db.database import init_schema
from apps.services.stores.sqlite_db.seed import seed_database


@dataclass
class AppDependencies:
    graph: WarehouseCopilotGraph


@lru_cache(maxsize=1)
def get_app_dependencies() -> AppDependencies:
    """Initialize SQLite schema/seed (if empty) and build the LangGraph workflow."""
    settings = get_settings()
    db_path = settings.resolved_db_path
    if not db_path.exists():
        seed_database(db_path=db_path, reference_today=settings.effective_today)
    else:
        init_schema(db_path=db_path)

    llm = create_chat_model(settings)
    graph = WarehouseCopilotGraph(llm=llm, checkpoint_db_path=settings.resolved_checkpoint_db_path)
    return AppDependencies(graph=graph)
