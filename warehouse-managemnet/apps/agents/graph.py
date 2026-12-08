"""LangGraph multi-agent workflow wiring with SqliteSaver checkpointing."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command

from apps.agents.coordinator.coordinator_agent import CoordinatorAgent
from apps.agents.execution.execution_agent import ExecutionAgent
from apps.agents.hitl.hitl_gate import execution_tools_node, hitl_approval_gate
from apps.agents.insights.insights_agent import InsightsAgent
from apps.agents.models.agents_state import AgentState
from apps.agents.tools.insights_tools import INSIGHTS_TOOLS
from apps.helpers.config import get_settings

MAX_COORDINATOR_ITERATIONS = 8
MAX_INSIGHTS_ITERATIONS = 3
MAX_EXECUTION_ITERATIONS = 4


class WarehouseCopilotGraph:
    """Compiled LangGraph multi-agent workflow with persistent HITL state."""

    def __init__(
        self,
        llm: BaseChatModel,
        checkpoint_db_path: Path | None = None,
    ) -> None:
        self.llm = llm
        target_cp = checkpoint_db_path or get_settings().resolved_checkpoint_db_path
        target_cp.parent.mkdir(parents=True, exist_ok=True)
        self._cp_conn = sqlite3.connect(str(target_cp), check_same_thread=False)
        self.checkpointer = SqliteSaver(self._cp_conn)
        self.graph = self._build_graph()

    @staticmethod
    def _coordinator_edge(state: AgentState) -> str:
        if state.coordinator_agent.iterations > MAX_COORDINATOR_ITERATIONS:
            return "end"
        if state.coordinator_agent.final_answer and not state.coordinator_agent.plan:
            return "end"
        nxt = state.coordinator_agent.next_agent
        if nxt in {"insights_agent", "execution_agent"}:
            return nxt
        return "end"

    @staticmethod
    def _insights_edge(state: AgentState) -> str:
        if state.insights_agent.final_answer:
            return "coordinator"
        if state.insights_agent.iterations > MAX_INSIGHTS_ITERATIONS:
            return "coordinator"
        if state.insights_agent.tool_calls:
            return "insights_tools"
        return "coordinator"

    @staticmethod
    def _execution_edge(state: AgentState) -> str:
        if state.execution_agent.tool_calls and state.execution_agent.iterations <= MAX_EXECUTION_ITERATIONS:
            return "hitl_gate"
        # When both Insights and Execution (or multi-step plan) ran this turn, return to Coordinator
        # so it can execute remaining steps or combine both specialists' results into one answer.
        if state.insights_agent.iterations > 0 or len(state.coordinator_agent.plan) > 1:
            return "coordinator"
        if state.execution_agent.final_answer:
            return "end"
        return "coordinator"

    def _build_graph(self):
        wf = StateGraph(AgentState)

        wf.add_node("coordinator_agent", CoordinatorAgent(self.llm))
        wf.add_node("insights_agent", InsightsAgent(self.llm))
        wf.add_node("insights_tools", ToolNode(INSIGHTS_TOOLS))
        wf.add_node("execution_agent", ExecutionAgent(self.llm))
        wf.add_node("hitl_gate", hitl_approval_gate)
        wf.add_node("execution_tools", execution_tools_node)

        wf.add_edge(START, "coordinator_agent")
        wf.add_conditional_edges(
            "coordinator_agent",
            self._coordinator_edge,
            {
                "insights_agent": "insights_agent",
                "execution_agent": "execution_agent",
                "end": END,
            },
        )

        wf.add_conditional_edges(
            "insights_agent",
            self._insights_edge,
            {
                "insights_tools": "insights_tools",
                "coordinator": "coordinator_agent",
            },
        )
        wf.add_edge("insights_tools", "insights_agent")

        wf.add_conditional_edges(
            "execution_agent",
            self._execution_edge,
            {
                "hitl_gate": "hitl_gate",
                "coordinator": "coordinator_agent",
                "end": END,
            },
        )
        wf.add_edge("execution_tools", "execution_agent")

        return wf.compile(checkpointer=self.checkpointer)

    def _format_result(self, thread_id: str, output: dict[str, Any]) -> dict[str, Any]:
        snapshot = self.graph.get_state({"configurable": {"thread_id": thread_id}})
        interrupts = []
        for task in snapshot.tasks:
            for intr in getattr(task, "interrupts", []) or []:
                interrupts.append(intr.value)

        if interrupts:
            return {
                "thread_id": thread_id,
                "status": "awaiting_approval",
                "pending_approval": interrupts[0],
                "answer": "",
            }

        answer = output.get("answer") or ""
        if not answer and snapshot.values.get("messages"):
            answer = str(snapshot.values["messages"][-1].content)
        return {
            "thread_id": thread_id,
            "status": "completed",
            "pending_approval": None,
            "answer": answer,
        }

    def chat(self, thread_id: str, message: str, trace_id: str = "") -> dict[str, Any]:
        """Start or continue a conversation turn for a thread."""
        config = {"configurable": {"thread_id": thread_id}}
        # Reset per-turn iteration counters while preserving conversation messages.
        initial_state: dict[str, Any] = {
            "messages": [HumanMessage(content=message)],
            "thread_id": thread_id,
            "trace_id": trace_id or thread_id,
            "coordinator_agent": {"iterations": 0, "plan": [], "next_agent": "", "final_answer": False},
            "insights_agent": {"iterations": 0, "tool_calls": [], "final_answer": False},
            "execution_agent": {"iterations": 0, "tool_calls": [], "final_answer": False},
        }
        output = self.graph.invoke(initial_state, config=config)
        return self._format_result(thread_id, output)

    def resume_hitl(self, thread_id: str, approved: bool) -> dict[str, Any]:
        """Resume a paused thread with manager approval or rejection."""
        config = {"configurable": {"thread_id": thread_id}}
        output = self.graph.invoke(Command(resume={"approved": approved}), config=config)
        return self._format_result(thread_id, output)

    def close(self) -> None:
        self._cp_conn.close()
