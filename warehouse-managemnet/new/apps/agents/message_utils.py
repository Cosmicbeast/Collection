"""Shared message projection and content normalization helpers for agents."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage


def extract_text(content: Any) -> str:
    """Normalize string or Gemini-style list-of-blocks message content to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(p for p in parts if p)
    return str(content) if content is not None else ""


def project_messages_for_specialist(
    system_prompt: str,
    history: list[BaseMessage],
    allowed_tool_names: set[str],
    max_turns: int = 10,
) -> list[BaseMessage]:
    """D14: Keep last max_turns of history; keep own active tool calls and project older turns to text."""
    recent = history[-(max_turns * 2) :] if len(history) > max_turns * 2 else history
    projected: list[BaseMessage] = [SystemMessage(content=system_prompt)]
    kept_call_ids: set[str] = set()

    for msg in recent:
        if isinstance(msg, HumanMessage):
            projected.append(msg)
        elif isinstance(msg, AIMessage):
            tcs = getattr(msg, "tool_calls", None) or []
            own_tcs = [tc for tc in tcs if tc.get("name") in allowed_tool_names]
            if own_tcs:
                kept_call_ids.update(tc.get("id", "") for tc in own_tcs)
                projected.append(msg)
            else:
                text = extract_text(msg.content).strip()
                if text:
                    projected.append(AIMessage(content=text))
        elif isinstance(msg, ToolMessage):
            if msg.tool_call_id in kept_call_ids:
                projected.append(msg)
            else:
                projected.append(HumanMessage(content=f"[Earlier Tool Result]: {msg.content}"))

    # Gemini 3.x rejects requests ending with an AIMessage (no model prefilling).
    if not projected or not isinstance(projected[-1], (HumanMessage, ToolMessage)):
        projected.append(
            HumanMessage(
                content="Proceed with your assigned step for the manager's latest request based on the context above."
            )
        )

    return projected
