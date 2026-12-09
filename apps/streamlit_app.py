"""Streamlit web UI with persistent thread memory and live token streaming."""

from __future__ import annotations

import asyncio
import html
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent.graph import build_task_notes_graph
from agent.utils.config import get_settings, load_settings
from agent.utils.db import (
    DEFAULT_CHECKPOINT_DB,
    DEFAULT_WORKSPACE_DB,
    ensure_workspace_db,
    find_notes,
    query_tasks,
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2rem;
        max-width: 1180px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #131926 0%, #0F172A 100%);
        border: 1px solid rgba(16, 185, 129, 0.28);
        border-radius: 14px;
        padding: 1.2rem 1.5rem;
        margin-bottom: 1.2rem;
    }
    .hero-title {
        font-size: 1.6rem;
        font-weight: 700;
        color: #F9FAFB;
        margin: 0;
    }
    .hero-subtitle {
        color: #9CA3AF;
        font-size: 0.9rem;
        margin-top: 0.3rem;
        margin-bottom: 0.65rem;
    }
    .status-pill {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 600;
        color: #34D399;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-radius: 999px;
        padding: 0.18rem 0.68rem;
        margin-right: 0.45rem;
    }
    .kpi-card {
        background: #131926;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 0.85rem 1.05rem;
        margin-bottom: 1rem;
    }
    .kpi-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #9CA3AF;
        margin-bottom: 0.2rem;
    }
    .kpi-value {
        font-size: 1.15rem;
        font-weight: 600;
        color: #F3F4F6;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
</style>
"""


def _render_hero() -> None:
    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-title">Task &amp; Notes Organizer Agent</div>
            <div class="hero-subtitle">
                Persistent SQLite memory across sessions with live token-by-token streaming
            </div>
            <span class="status-pill">SqliteSaver Checkpointing</span>
            <span class="status-pill">astream_events v2</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_kpis(thread_id: str, open_tasks: int, notes_count: int, model_name: str) -> None:
    cards = [
        ("Active Thread", thread_id),
        ("Open Tasks", str(open_tasks)),
        ("Saved Notes", str(notes_count)),
        ("LLM Model", model_name),
    ]
    cols = st.columns(4)
    for col, (label, val) in zip(cols, cards):
        col.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">{html.escape(label)}</div>
                <div class="kpi-value" title="{html.escape(val)}">{html.escape(val)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _load_thread_history(thread_id: str) -> list[dict[str, str]]:
    """Read persisted Human/AI messages for a thread_id from SqliteSaver."""
    graph = build_task_notes_graph(
        workspace_db=DEFAULT_WORKSPACE_DB, checkpoint_db=DEFAULT_CHECKPOINT_DB
    )
    snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
    messages = snapshot.values.get("messages", []) if snapshot and snapshot.values else []
    turns: list[dict[str, str]] = []
    for msg in messages:
        if isinstance(msg, HumanMessage) and msg.content:
            turns.append({"role": "user", "content": str(msg.content)})
        elif isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
            turns.append({"role": "assistant", "content": str(msg.content)})
    return turns


async def _run_streaming_turn(
    thread_id: str,
    prompt: str,
    recursion_limit: int,
    status_placeholder: Any,
    answer_placeholder: Any,
) -> tuple[str, list[str]]:
    """Run one turn via astream_events(v2) and stream tokens live into Streamlit."""
    DEFAULT_CHECKPOINT_DB.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": recursion_limit,
    }
    tool_events: list[str] = []
    full_text = ""

    async with AsyncSqliteSaver.from_conn_string(str(DEFAULT_CHECKPOINT_DB)) as saver:
        graph = build_task_notes_graph(
            workspace_db=DEFAULT_WORKSPACE_DB, checkpointer=saver
        )
        async for event in graph.astream_events(
            {"messages": [HumanMessage(content=prompt)]},
            config=config,
            version="v2",
        ):
            ev_type = event["event"]
            node_name = event.get("metadata", {}).get("langgraph_node")

            if ev_type == "on_tool_start":
                label = f"Running tool: `{event['name']}`..."
                tool_events.append(label)
                status_placeholder.info(label)
            elif ev_type == "on_tool_end":
                status_placeholder.empty()
            elif ev_type == "on_chat_model_stream" and node_name == "agent":
                chunk = event["data"].get("chunk")
                token = getattr(chunk, "content", "") if chunk else ""
                if token:
                    full_text += token
                    answer_placeholder.markdown(full_text + " |")

    answer_placeholder.markdown(full_text)
    return full_text, tool_events


def _render_board_tab() -> None:
    """Display live tasks and notes stored in workspace.db."""
    col_tasks, col_notes = st.columns(2)
    with col_tasks:
        st.subheader("Tasks")
        status_filter = st.selectbox("Filter Status", ["open", "done", "all"], index=0)
        tasks = query_tasks(DEFAULT_WORKSPACE_DB, status=status_filter)
        if tasks:
            st.dataframe(tasks, use_container_width=True)
        else:
            st.info("No tasks match this filter yet.")

    with col_notes:
        st.subheader("Notes")
        keyword = st.text_input("Search Notes", placeholder="Filter by keyword or tag...")
        notes = find_notes(DEFAULT_WORKSPACE_DB, keyword=keyword)
        if notes:
            st.dataframe(notes, use_container_width=True)
        else:
            st.info("No notes found.")


def main() -> None:
    load_settings()
    settings = get_settings()
    ensure_workspace_db(DEFAULT_WORKSPACE_DB)

    st.set_page_config(page_title="Task & Notes Agent", layout="wide")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    _render_hero()

    st.sidebar.header("Session Memory")
    thread_id = st.sidebar.text_input("Thread ID", value="work-session").strip() or "default"
    recursion_limit = st.sidebar.slider(
        "Max ReAct Steps", min_value=8, max_value=40, value=settings.default_recursion_limit, step=2
    )

    st.sidebar.divider()
    st.sidebar.subheader("Sample Multi-Turn Prompts")
    samples = [
        "Add a task to review the LangGraph PR.",
        "Set that task's priority to high and list all open tasks.",
        "Save a note titled 'Streaming Rule' saying always filter astream_events by langgraph_node.",
    ]
    selected_sample = None
    for idx, text in enumerate(samples):
        if st.sidebar.button(text, key=f"sample_{idx}", use_container_width=True):
            selected_sample = text

    open_tasks = query_tasks(DEFAULT_WORKSPACE_DB, status="open")
    all_notes = find_notes(DEFAULT_WORKSPACE_DB, keyword="")
    _render_kpis(thread_id, len(open_tasks), len(all_notes), settings.groq_model)

    tab_chat, tab_board = st.tabs(["Chat & Live Stream", "Tasks & Notes Board"])

    with tab_board:
        _render_board_tab()

    with tab_chat:
        history = _load_thread_history(thread_id)
        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        prompt = st.chat_input("Ask to add, update, or summarize tasks & notes...") or selected_sample
        if prompt:
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                status_box = st.empty()
                answer_box = st.empty()
                _, tools_used = asyncio.run(
                    _run_streaming_turn(
                        thread_id=thread_id,
                        prompt=prompt,
                        recursion_limit=recursion_limit,
                        status_placeholder=status_box,
                        answer_placeholder=answer_box,
                    )
                )
                if tools_used:
                    st.caption("Tools used: " + " -> ".join(tools_used))
            st.rerun()


if __name__ == "__main__":
    main()
