"""Coordinator agent node responsible for intent routing and response synthesis."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from apps.agents.message_utils import extract_text
from apps.agents.models.agents_state import AgentState
from apps.agents.models.schemas import CoordinatorResponse
from apps.helpers.config import get_settings
from apps.helpers.prompt_management import load_prompt


def _build_coordinator_messages(
    system_prompt: str,
    history: list[BaseMessage],
    working_memory: dict | None = None,
    max_turns: int = 10,
) -> list[BaseMessage]:
    """D14: Project last 10 turns + structured working memory into a provider-safe sequence."""
    prompt_text = system_prompt
    if working_memory:
        import json

        prompt_text += f"\n\nStructured Working Memory:\n{json.dumps(working_memory, default=str)[:1500]}"
    recent = history[-(max_turns * 2) :] if len(history) > max_turns * 2 else history
    projected: list[BaseMessage] = [SystemMessage(content=prompt_text)]
    for msg in recent:
        if isinstance(msg, HumanMessage):
            projected.append(msg)
        elif isinstance(msg, AIMessage):
            text = extract_text(msg.content).strip()
            if text:
                projected.append(AIMessage(content=text))
        elif isinstance(msg, ToolMessage):
            projected.append(HumanMessage(content=f"[Specialist Tool Output]: {msg.content}"))

    # Gemini 3.x rejects requests whose final turn is an AIMessage (no model prefilling).
    if not projected or not isinstance(projected[-1], HumanMessage):
        projected.append(
            HumanMessage(
                content=(
                    "Review the conversation and EVERY part of the manager's latest request above. "
                    "If the manager also requested an operational action (create/assign/schedule/raise/update/send) "
                    "that has not yet been handled by execution_agent, DO NOT finish yet — set "
                    "next_agent='execution_agent' and final_answer=false. "
                    "Only if ALL parts of the request are finished (or a specialist asked a clarifying question), "
                    "set next_agent='end', final_answer=true, and combine the findings and reference ID in `answer`."
                )
            )
        )
    return projected


class CoordinatorAgent:
    """Routes user requests to Insights or Execution specialists and synthesizes replies."""

    def __init__(self, llm: BaseChatModel) -> None:
        self.structured_llm = llm.with_structured_output(CoordinatorResponse)

    def __call__(self, state: AgentState) -> dict:
        settings = get_settings()
        system_prompt = load_prompt(
            "coordinator.yml",
            "coordinator_agent",
            warehouse_id=settings.managed_warehouse_id,
        )
        messages = _build_coordinator_messages(system_prompt, state.messages, state.working_memory)
        decision: CoordinatorResponse = self.structured_llm.invoke(messages)

        new_messages = [AIMessage(content=decision.answer)] if decision.final_answer and decision.answer else []
        return {
            "messages": new_messages,
            "answer": decision.answer if decision.final_answer else state.answer,
            "coordinator_agent": {
                "iterations": state.coordinator_agent.iterations + 1,
                "plan": [p.model_dump() for p in decision.plan],
                "next_agent": decision.next_agent,
                "final_answer": decision.final_answer,
            },
        }
