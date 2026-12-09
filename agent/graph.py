"""Stateful ReAct LangGraph agent with persistent SqliteSaver memory."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent.utils.config import get_llm, load_settings
from agent.utils.db import (
    DEFAULT_CHECKPOINT_DB,
    DEFAULT_WORKSPACE_DB,
    ensure_workspace_db,
)
from agent.utils.nodes import make_agent_node
from agent.utils.state import AgentState
from agent.utils.tools import build_workspace_tools


def build_sync_checkpointer(db_path: Path | None = None):
    """Create a sync SqliteSaver when available, falling back to MemorySaver."""
    if db_path is not None:
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver

            db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(db_path), check_same_thread=False)
            return SqliteSaver(conn)
        except ImportError:
            pass
    return MemorySaver()


def build_task_notes_graph(
    workspace_db: Path = DEFAULT_WORKSPACE_DB,
    checkpointer: Any | None = None,
    checkpoint_db: Path | None = DEFAULT_CHECKPOINT_DB,
):
    """Compile a stateful ReAct StateGraph with persistent checkpointing."""
    load_settings()
    ensure_workspace_db(workspace_db)

    tools = build_workspace_tools(workspace_db)
    llm_with_tools = get_llm().bind_tools(tools)

    builder = StateGraph(AgentState)
    builder.add_node("agent", make_agent_node(llm_with_tools))
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")

    saver = checkpointer if checkpointer is not None else build_sync_checkpointer(checkpoint_db)
    return builder.compile(checkpointer=saver)


# Default compiled graph exported for LangGraph CLI / Studio (`langgraph.json`)
try:
    load_settings()
    graph = build_task_notes_graph()
except EnvironmentError:
    graph = None
