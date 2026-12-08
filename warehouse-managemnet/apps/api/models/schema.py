"""Pydantic request and response schemas for the FastAPI layer."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    thread_id: str = Field(default="manager-session-1", min_length=1)
    message: str = Field(min_length=1)


class HitlRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool


class AgentApiResponse(BaseModel):
    thread_id: str
    status: str
    answer: str = ""
    pending_approval: dict[str, Any] | None = None
