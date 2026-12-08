"""Execution agent node for preparing approval-gated warehouse actions (Activities 11-30)."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage

from apps.agents.message_utils import extract_text, project_messages_for_specialist
from apps.agents.models.agents_state import AgentState
from apps.agents.models.schemas import ToolCallSpec
from apps.agents.tools.execution_registry import ALL_EXECUTION_TOOLS
from apps.helpers.config import get_settings
from apps.helpers.prompt_management import load_prompt

EXECUTION_TOOL_NAMES = {t.name for t in ALL_EXECUTION_TOOLS}


class ExecutionAgent:
    """Collects missing action details and emits tool calls routed through the HITL gate."""

    def __init__(self, llm: BaseChatModel) -> None:
        self.llm_with_tools = llm.bind_tools(ALL_EXECUTION_TOOLS)

    def __call__(self, state: AgentState) -> dict:
        settings = get_settings()
        system_prompt = load_prompt(
            "execution.yml",
            "execution_agent",
            warehouse_id=settings.managed_warehouse_id,
            today=settings.effective_today.isoformat(),
        )
        messages = project_messages_for_specialist(system_prompt, state.messages, EXECUTION_TOOL_NAMES)
        response: AIMessage = self.llm_with_tools.invoke(messages)

        tool_calls = [
            ToolCallSpec(
                id=tc.get("id", ""),
                name=tc["name"],
                arguments=tc.get("args", {}),
            )
            for tc in (response.tool_calls or [])
        ]
        is_final = len(tool_calls) == 0
        text_answer = extract_text(response.content)

        return {
            "messages": [response] if tool_calls else [AIMessage(id=response.id, content=text_answer)],
            "answer": text_answer if is_final else state.answer,
            "execution_agent": {
                "iterations": state.execution_agent.iterations + 1,
                "tool_calls": [tc.model_dump() for tc in tool_calls],
                "final_answer": is_final,
            },
        }
