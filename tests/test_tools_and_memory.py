"""Unit tests for workspace tools, schemas, and SqliteSaver checkpointer."""

from __future__ import annotations

from pathlib import Path

from langchain_core.messages import HumanMessage

from agent.graph import build_sync_checkpointer
from agent.utils.tools import build_workspace_tools


def test_workspace_tools_roundtrip(tmp_path: Path) -> None:
    db_path = tmp_path / "workspace.db"
    tools = {t.name: t for t in build_workspace_tools(db_path)}

    task = tools["add_task"].invoke({"title": "Write tests", "priority": "high"})
    assert task["id"] == 1

    updated = tools["update_task"].invoke({"task_id": 1, "status": "done"})
    assert updated["status"] == "done"

    listed = tools["list_tasks"].invoke({"status": "done"})
    assert listed["count"] == 1

    tools["add_note"].invoke(
        {"title": "Memory Note", "content": "Use thread_id per session.", "tags": "memory"}
    )
    notes = tools["search_notes"].invoke({"keyword": "thread_id"})
    assert notes["count"] == 1


def test_sync_checkpointer_persists_across_instances(tmp_path: Path) -> None:
    ckpt_db = tmp_path / "checkpoints.db"
    saver_1 = build_sync_checkpointer(ckpt_db)
    config = {"configurable": {"thread_id": "persist-check", "checkpoint_ns": ""}}
    checkpoint = {
        "v": 1,
        "id": "ckpt-1",
        "ts": "2026-12-09T12:00:00+00:00",
        "channel_values": {"messages": [HumanMessage(content="Remember task #1")]},
        "channel_versions": {"messages": 1},
        "versions_seen": {},
    }
    saver_1.put(config, checkpoint, {"source": "input", "step": 0, "writes": {}}, {})

    # Re-open from disk to prove persistence
    saver_2 = build_sync_checkpointer(ckpt_db)
    restored = saver_2.get(config)
    assert restored is not None
    assert restored["channel_values"]["messages"][0].content == "Remember task #1"
