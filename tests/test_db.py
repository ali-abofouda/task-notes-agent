"""Unit tests for SQLite tasks and notes CRUD operations."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent.utils.db import (
    create_note,
    create_task,
    ensure_workspace_db,
    find_notes,
    query_tasks,
    update_task_record,
)


@pytest.fixture()
def workspace_db(tmp_path: Path) -> Path:
    return ensure_workspace_db(tmp_path / "workspace.db")


def test_task_crud_lifecycle(workspace_db: Path) -> None:
    created = create_task(workspace_db, title="Review PR", priority="medium")
    assert created["id"] == 1
    assert created["status"] == "open"

    updated = update_task_record(workspace_db, task_id=1, status="done", priority="high")
    assert updated["status"] == "done"
    assert updated["priority"] == "high"

    done_tasks = query_tasks(workspace_db, status="done")
    assert len(done_tasks) == 1
    assert done_tasks[0]["title"] == "Review PR"


def test_update_missing_task_returns_error(workspace_db: Path) -> None:
    res = update_task_record(workspace_db, task_id=999, status="done")
    assert "error" in res


def test_note_create_and_search(workspace_db: Path) -> None:
    create_note(
        workspace_db,
        title="LangGraph Streaming",
        content="Filter astream_events by langgraph_node.",
        tags="langgraph,streaming",
    )
    matches = find_notes(workspace_db, keyword="streaming")
    assert len(matches) == 1
    assert matches[0]["title"] == "LangGraph Streaming"
