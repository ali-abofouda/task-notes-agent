"""Async streaming CLI for the Task & Notes Organizer Agent."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent.graph import build_task_notes_graph
from agent.utils.config import get_settings
from agent.utils.db import DEFAULT_CHECKPOINT_DB, DEFAULT_WORKSPACE_DB


async def stream_turn(
    thread_id: str,
    prompt: str,
    workspace_db: Path = DEFAULT_WORKSPACE_DB,
    checkpoint_db: Path = DEFAULT_CHECKPOINT_DB,
) -> None:
    """Stream tool lifecycle and agent tokens for a single turn."""
    cfg = get_settings()
    checkpoint_db.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": cfg.default_recursion_limit,
    }

    async with AsyncSqliteSaver.from_conn_string(str(checkpoint_db)) as saver:
        graph = build_task_notes_graph(workspace_db=workspace_db, checkpointer=saver)
        print("\nAssistant> ", end="", flush=True)
        async for event in graph.astream_events(
            {"messages": [HumanMessage(content=prompt)]},
            config=config,
            version="v2",
        ):
            ev_type = event["event"]
            node_name = event.get("metadata", {}).get("langgraph_node")

            if ev_type == "on_tool_start":
                print(f"\n[tool: {event['name']}] running...", flush=True)
            elif ev_type == "on_tool_end":
                print(f"[tool: {event['name']}] done.\nAssistant> ", end="", flush=True)
            elif ev_type == "on_chat_model_stream" and node_name == "agent":
                chunk = event["data"].get("chunk")
                token = getattr(chunk, "content", "") if chunk else ""
                if token:
                    print(token, end="", flush=True)
        print()


async def interactive_loop(thread_id: str) -> None:
    print(f"Task & Notes Agent ready (thread_id='{thread_id}'). Type 'exit' to quit.")
    while True:
        try:
            prompt = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not prompt or prompt.lower() in {"exit", "quit"}:
            break
        await stream_turn(thread_id=thread_id, prompt=prompt)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Task & Notes Organizer Agent with persistent memory and token streaming."
    )
    parser.add_argument("--thread", default="default", help="Conversation thread_id.")
    parser.add_argument("--query", default=None, help="Single prompt to run and exit.")
    args = parser.parse_args()

    if args.query:
        asyncio.run(stream_turn(thread_id=args.thread, prompt=args.query))
    else:
        asyncio.run(interactive_loop(thread_id=args.thread))


if __name__ == "__main__":
    main()
