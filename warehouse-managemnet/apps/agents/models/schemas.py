"""Pydantic schemas for agent outputs, tool payloads, and HITL previews."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, PositiveInt


class ToolCallSpec(BaseModel):
    """Structured representation of a pending tool invocation."""

    id: str = ""
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class Delegation(BaseModel):
    """Single step in the Coordinator's execution plan."""

    agent: Literal["insights_agent", "execution_agent"]
    task: str


class CoordinatorResponse(BaseModel):
    """Structured routing decision emitted by the Coordinator agent."""

    next_agent: Literal["insights_agent", "execution_agent", "end"]
    plan: list[Delegation] = Field(default_factory=list)
    final_answer: bool = False
    answer: str = ""


class ActionPreview(BaseModel):
    """Human-readable preview presented before executing any write action."""

    approval_id: str
    tool_name: str
    summary: str
    details: dict[str, Any]
    idempotency_key: str


class ReplenishmentInput(BaseModel):
    """Validated inputs for Activity 16 (reserve-to-picking replenishment task)."""

    sku_id: str = Field(min_length=1, description="SKU identifier, e.g. SKU-01")
    qty: PositiveInt = Field(description="Positive quantity to move to picking bin")
    source_bin_id: str = Field(min_length=1, description="Reserve bin ID in WH-01")
    dest_bin_id: str = Field(min_length=1, description="Picking bin ID in WH-01")
    owner: str = Field(min_length=1, description="Staff ID (STF-01) or staff name (e.g. Ravi)")
    notes: str = Field(default="", description="Optional operator instructions")
