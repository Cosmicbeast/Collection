"""Typed LangGraph state definitions with per-agent iteration bounds."""

from __future__ import annotations

from typing import Annotated, Any

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

from apps.agents.models.schemas import ActionPreview, Delegation, ToolCallSpec


class CoordinatorState(BaseModel):
    """Tracking fields for Coordinator routing and loop protection."""

    iterations: int = 0
    plan: list[Delegation] = Field(default_factory=list)
    next_agent: str = ""
    final_answer: bool = False


class SpecialistState(BaseModel):
    """Tracking fields for Insights or Execution specialist agents."""

    iterations: int = 0
    tool_calls: list[ToolCallSpec] = Field(default_factory=list)
    final_answer: bool = False


class AgentState(BaseModel):
    """Root state persisted across turns by LangGraph SqliteSaver."""

    messages: Annotated[list[Any], add_messages] = Field(default_factory=list)
    thread_id: str = "default"
    trace_id: str = ""
    coordinator_agent: CoordinatorState = Field(default_factory=CoordinatorState)
    insights_agent: SpecialistState = Field(default_factory=SpecialistState)
    execution_agent: SpecialistState = Field(default_factory=SpecialistState)
    pending_preview: ActionPreview | None = None
    working_memory: dict[str, Any] = Field(default_factory=dict)
    answer: str = ""
