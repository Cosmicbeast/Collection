"""Read-only Insights agent node for Activities 01-10."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage

from apps.agents.message_utils import extract_text, project_messages_for_specialist
from apps.agents.models.agents_state import AgentState
from apps.agents.models.schemas import ToolCallSpec
from apps.agents.tools.insights_tools import INSIGHTS_TOOLS
from apps.helpers.config import get_settings
from apps.helpers.prompt_management import load_prompt

INSIGHTS_TOOL_NAMES = {t.name for t in INSIGHTS_TOOLS}


def _extract_working_memory(history: list[Any], existing: dict[str, Any]) -> dict[str, Any]:
    """D14: Capture numbered latest insight results and current focus entity."""
    import json

    wm = dict(existing)
    for msg in reversed(history):
        if isinstance(msg, ToolMessage):
            try:
                data = json.loads(str(msg.content))
            except ValueError:
                break
            if isinstance(data, dict):
                for list_key in ("priorities", "low_picking_bins", "low_or_oos_skus", "at_risk_orders", "discrepancies", "deliveries"):
                    rows = data.get(list_key)
                    if isinstance(rows, list) and rows:
                        wm["numbered_results"] = [
                            {"#": idx + 1, "item": r.get("reference_id") or r.get("sku_id") or r.get("order_id") or r.get("bin_id") or r.get("delivery_id")}
                            for idx, r in enumerate(rows[:10])
                        ]
                        first = rows[0]
                        wm["current_focus"] = (
                            first.get("sku_id") or first.get("order_id") or first.get("reference_id") or first.get("bin_id")
                        )
                        break
            break
    return wm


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
            "working_memory": _extract_working_memory(state.messages, state.working_memory),
            "insights_agent": {
                "iterations": state.insights_agent.iterations + 1,
                "tool_calls": [tc.model_dump() for tc in tool_calls],
                "final_answer": is_final,
            },
        }
