"""Read-only Insights agent node for Activities 01-10."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage

from apps.agents.message_utils import extract_text, project_messages_for_specialist
from apps.agents.models.agents_state import AgentState
from apps.agents.models.schemas import ToolCallSpec
from apps.agents.tools.insights_tools import INSIGHTS_TOOLS
from apps.helpers.config import get_settings
from apps.helpers.prompt_management import load_prompt

INSIGHTS_TOOL_NAMES = {t.name for t in INSIGHTS_TOOLS}


class InsightsAgent:
    """Read-only analyst agent bound strictly to deterministic query tools."""

    def __init__(self, llm: BaseChatModel) -> None:
        self.llm_with_tools = llm.bind_tools(INSIGHTS_TOOLS)

    def __call__(self, state: AgentState) -> dict:
        settings = get_settings()
        system_prompt = load_prompt(
            "insights.yml",
            "insights_agent",
            warehouse_id=settings.managed_warehouse_id,
            today=settings.effective_today.isoformat(),
        )
        messages = project_messages_for_specialist(system_prompt, state.messages, INSIGHTS_TOOL_NAMES)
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
            "insights_agent": {
                "iterations": state.insights_agent.iterations + 1,
                "tool_calls": [tc.model_dump() for tc in tool_calls],
                "final_answer": is_final,
            },
        }
