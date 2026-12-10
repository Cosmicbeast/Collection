"""Standard typed API and service response contracts from 09-implementation-contracts.md."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class PreviewStatus(str, Enum):
    PENDING = "PENDING"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"
    REFUSED = "REFUSED"
    APPROVED = "APPROVED"


class InsightResponse(BaseModel):
    status: Literal["ok", "empty", "missing_data", "error"]
    capability: str
    as_of: str
    period: str | None = None
    items: list[dict[str, Any]] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    missing: list[str] = Field(default_factory=list)
    rule_description: str = ""
    source_refs: list[str] = Field(default_factory=list)
    suggestions: list[dict[str, Any]] = Field(default_factory=list)


class PreparationResponse(BaseModel):
    status: Literal["ready", "needs_input", "conflict", "invalid", "error"]
    message: str = ""
    missing_fields: list[str] = Field(default_factory=list)
    alternatives: list[dict[str, Any]] = Field(default_factory=list)
    existing_reference: str | None = None
    preview: dict[str, Any] | None = None


class DecisionResponse(BaseModel):
    status: Literal["committed", "rejected", "superseded", "stale", "invalid", "outcome_unknown", "error"]
    preview_id: str
    result_refs: list[str] = Field(default_factory=list)
    message: str = ""
