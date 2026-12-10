"""Pydantic request and response schemas for the FastAPI layer."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    thread_id: str = Field(default="manager-session-1", min_length=1)
    message: str = Field(min_length=1)


class HitlRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool
    payload_hash: str | None = None


class TaskUpdateProposeRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    ref_id: str = Field(min_length=1)
    status: Literal["OPEN", "IN_PROGRESS", "ESCALATED", "CLOSED"]
    notes: str = Field(min_length=1)


class AgentApiResponse(BaseModel):
    thread_id: str
    status: str
    answer: str = ""
    pending_approval: dict[str, Any] | None = None
