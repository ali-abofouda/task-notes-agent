"""Modern SaaS-style Streamlit web application for the Task & Notes Organizer Agent."""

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

WEBSITE_CSS = """
<style>
    /* Hide default Streamlit chrome for a clean web-app look */
    #MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; height: 0; }
    [data-testid="stSidebar"] { display: none; }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1320px;
    }

    /* Top SaaS Navigation Bar */
    .navbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: rgba(19, 25, 38, 0.92);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 0.9rem 1.4rem;
        margin-bottom: 1.25rem;
        backdrop-filter: blur(10px);
    }
    .brand-wrap {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .brand-mark {
        width: 34px;
        height: 34px;
        border-radius: 9px;
        background: linear-gradient(135deg, #10B981, #059669);
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        color: #06281E;
        font-size: 0.95rem;
    }
    .brand-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #F9FAFB;
        line-height: 1.2;
    }
    .brand-sub {
        font-size: 0.78rem;
        color: #9CA3AF;
    }
    .nav-pills {
        display: flex;
        gap: 0.5rem;
        align-items: center;
    }
    .nav-pill {
        font-size: 0.74rem;
        font-weight: 600;
        color: #34D399;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 999px;
        padding: 0.25rem 0.75rem;
    }
    .nav-pill-muted {
        font-size: 0.74rem;
        color: #CBD5E1;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 999px;
        padding: 0.25rem 0.75rem;
    }

    /* Stat Strip */
    .stat-card {
        background: #131926;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 12px;
        padding: 0.8rem 1rem;
        margin-bottom: 1rem;
    }
    .stat-label {
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9CA3AF;
    }
    .stat-value {
        font-size: 1.2rem;
        font-weight: 700;
        color: #F3F4F6;
        margin-top: 0.15rem;
    }

    /* Right Drawer Task & Note Cards */
    .item-card {
        background: #131926;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 0.75rem 0.9rem;
        margin-bottom: 0.6rem;
    }
    .item-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
    }
    .item-title {
        font-size: 0.9rem;
        font-weight: 600;
        color: #F3F4F6;
    }
    .item-meta {
        font-size: 0.75rem;
        color: #9CA3AF;
        margin-top: 0.25rem;
    }
    .badge-high {
        font-size: 0.68rem; font-weight: 700; color: #FCA5A5;
        background: rgba(239, 68, 68, 0.15); border: 1px solid rgba(239, 68, 68, 0.35);
        border-radius: 6px; padding: 0.1rem 0.45rem;
    }
    .badge-medium {
        font-size: 0.68rem; font-weight: 700; color: #93C5FD;
        background: rgba(59, 130, 246, 0.15); border: 1px solid rgba(59, 130, 246, 0.35);
        border-radius: 6px; padding: 0.1rem 0.45rem;
    }
    .badge-low {
        font-size: 0.68rem; font-weight: 700; color: #CBD5E1;
        background: rgba(148, 163, 184, 0.15); border: 1px solid rgba(148, 163, 184, 0.35);
        border-radius: 6px; padding: 0.1rem 0.45rem;
    }

    div.stButton > button {
        border-radius: 8px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        font-size: 0.82rem;
        transition: border-color 0.15s ease, background-color 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #10B981;
    }
</style>
"""


def _render_navbar(thread_id: str, model_name: str) -> None:
    st.markdown(
        f"""
        <div class="navbar">
            <div class="brand-wrap">
                <div class="brand-mark">TN</div>
                <div>
                    <div class="brand-title">TaskFlow Workspace</div>
                    <div class="brand-sub">Persistent AI Task &amp; Notes Organizer</div>
                </div>
            </div>
            <div class="nav-pills">
                <span class="nav-pill">SqliteSaver Active</span>
                <span class="nav-pill">Token Stream v2</span>
                <span class="nav-pill-muted">Thread: {html.escape(thread_id)}</span>
                <span class="nav-pill-muted">{html.escape(model_name)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_stats(open_count: int, done_count: int, notes_count: int, thread_id: str) -> None:
    cards = [
        ("Open Tasks", str(open_count)),
        ("Completed Tasks", str(done_count)),
        ("Saved Notes", str(notes_count)),
        ("Active Session", thread_id),
    ]
    cols = st.columns(4)
    for col, (label, val) in zip(cols, cards):
        col.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-label">{html.escape(label)}</div>
                <div class="stat-value">{html.escape(val)}</div>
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
    """Run one turn via astream_events(v2) and stream tokens live into the web UI."""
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
                label = f"Executing `{event['name']}`..."
                tool_events.append(event["name"])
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


def _render_live_drawer() -> None:
    """Render live Tasks and Notes cards on the right side panel."""
    with st.container(border=True):
        st.subheader("Live Tasks & Notes")

        drawer_tab_tasks, drawer_tab_notes = st.tabs(["Tasks", "Notes"])

        with drawer_tab_tasks:
            status_filter = st.radio(
                "View", ["open", "done", "all"], horizontal=True, label_visibility="collapsed"
            )
            tasks = query_tasks(DEFAULT_WORKSPACE_DB, status=status_filter)
            if not tasks:
                st.caption("No tasks found for this filter.")
            for task in tasks[:10]:
                prio = str(task["priority"]).lower()
                badge_cls = (
                    "badge-high"
                    if prio == "high"
                    else "badge-medium"
                    if prio == "medium"
                    else "badge-low"
                )
                due = f" | Due: {task['due_date']}" if task.get("due_date") else ""
                st.markdown(
                    f"""
                    <div class="item-card">
                        <div class="item-header">
                            <span class="item-title">#{task['id']} {html.escape(task['title'])}</span>
                            <span class="{badge_cls}">{html.escape(prio.upper())}</span>
                        </div>
                        <div class="item-meta">Status: {html.escape(task['status'])}{html.escape(due)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with drawer_tab_notes:
            kw = st.text_input("Search notes", placeholder="Keyword or tag...", label_visibility="collapsed")
            notes = find_notes(DEFAULT_WORKSPACE_DB, keyword=kw)
            if not notes:
                st.caption("No notes saved yet.")
            for note in notes[:8]:
                tags = f"Tags: {note['tags']}" if note.get("tags") else "No tags"
                st.markdown(
                    f"""
                    <div class="item-card">
                        <div class="item-title">{html.escape(note['title'])}</div>
                        <div class="item-meta">{html.escape(note['content'][:140])}</div>
                        <div class="item-meta">{html.escape(tags)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def main() -> None:
    load_settings()
    settings = get_settings()
    ensure_workspace_db(DEFAULT_WORKSPACE_DB)

    st.set_page_config(
        page_title="TaskFlow Workspace",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(WEBSITE_CSS, unsafe_allow_html=True)

    # Top controls row (Session Thread & Limit)
    ctrl_col1, ctrl_col2 = st.columns([3, 1])
    with ctrl_col1:
        thread_id = (
            st.text_input(
                "Session Thread ID (persists across restarts)",
                value="work-session",
                placeholder="e.g. work-session, personal, sprint-1",
            ).strip()
            or "default"
        )
    with ctrl_col2:
        recursion_limit = st.number_input(
            "Max Steps", min_value=8, max_value=40, value=settings.default_recursion_limit, step=2
        )

    _render_navbar(thread_id, settings.groq_model)

    open_tasks = query_tasks(DEFAULT_WORKSPACE_DB, status="open")
    done_tasks = query_tasks(DEFAULT_WORKSPACE_DB, status="done")
    all_notes = find_notes(DEFAULT_WORKSPACE_DB, keyword="")
    _render_stats(len(open_tasks), len(done_tasks), len(all_notes), thread_id)

    main_col, drawer_col = st.columns([1.85, 1.15], gap="large")

    with drawer_col:
        _render_live_drawer()

    with main_col:
        with st.container(border=True):
            st.subheader("AI Assistant")

            quick_prompts = [
                ("Add PR Task", "Add a task to review the LangGraph PR."),
                ("Raise Priority", "Set that task's priority to high and list all open tasks."),
                ("Save Note", "Save a note titled 'Streaming Rule' saying always filter astream_events by langgraph_node."),
                ("Daily Brief", "Summarize all my open tasks and recent notes."),
            ]
            btn_cols = st.columns(len(quick_prompts))
            selected_quick = None
            for col, (label, full_prompt) in zip(btn_cols, quick_prompts):
                if col.button(label, use_container_width=True):
                    selected_quick = full_prompt

            history = _load_thread_history(thread_id)
            chat_box = st.container(height=420, border=False)
            with chat_box:
                if not history:
                    st.info("Start a conversation or click a quick action above. Memory is saved per Thread ID.")
                for msg in history:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

            prompt = st.chat_input("Tell TaskFlow what to add, update, or summarize...") or selected_quick
            if prompt:
                with chat_box:
                    with st.chat_message("user"):
                        st.markdown(prompt)
                    with st.chat_message("assistant"):
                        status_box = st.empty()
                        answer_box = st.empty()
                        _, tools_used = asyncio.run(
                            _run_streaming_turn(
                                thread_id=thread_id,
                                prompt=prompt,
                                recursion_limit=int(recursion_limit),
                                status_placeholder=status_box,
                                answer_placeholder=answer_box,
                            )
                        )
                        if tools_used:
                            st.caption("Tools executed: " + " -> ".join(tools_used))
                st.rerun()


if __name__ == "__main__":
    main()
