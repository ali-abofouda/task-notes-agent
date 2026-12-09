"""Pure graph node definitions for the Task & Notes agent."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AnyMessage, SystemMessage

from agent.utils.prompts import SYSTEM_PROMPT
from agent.utils.state import AgentState


def make_agent_node(llm_with_tools: Any):
    """Create a pure agent node function bound to a tool-enabled LLM."""

    def agent_node(state: AgentState) -> dict[str, list[AnyMessage]]:
        messages = [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [llm_with_tools.invoke(messages)]}

    return agent_node
