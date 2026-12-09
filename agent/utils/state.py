"""Explicit typed state definition for the Task & Notes agent."""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared conversation state persisted across turns via Checkpointer."""

    messages: Annotated[list[AnyMessage], add_messages]
