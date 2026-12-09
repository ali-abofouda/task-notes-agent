"""LangGraph @tool wrappers for task and note management."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.tools import tool

from agent.utils.db import (
    create_note,
    create_task,
    find_notes,
    query_tasks,
    update_task_record,
)
from agent.utils.schemas import (
    AddNoteInput,
    AddTaskInput,
    ListTasksInput,
    PriorityLevel,
    SearchNotesInput,
    TaskStatus,
    UpdateTaskInput,
)


def build_workspace_tools(db_path: Path) -> list[Any]:
    """Create task and note management tools bound to a specific SQLite file."""

    @tool(args_schema=AddTaskInput)
    def add_task(
        title: str, priority: PriorityLevel = "medium", due_date: str | None = None
    ) -> dict[str, Any]:
        """Create a new task in SQLite and return the saved task including its ID."""
        return create_task(db_path, title=title, priority=priority, due_date=due_date)

    @tool(args_schema=UpdateTaskInput)
    def update_task(
        task_id: int,
        status: TaskStatus | None = None,
        priority: PriorityLevel | None = None,
    ) -> dict[str, Any]:
        """Update an existing task's status ('open'/'done') or priority ('low'/'medium'/'high')."""
        return update_task_record(db_path, task_id=task_id, status=status, priority=priority)

    @tool(args_schema=ListTasksInput)
    def list_tasks(
        status: TaskStatus | str = "open", priority: PriorityLevel | None = None
    ) -> dict[str, Any]:
        """List tasks filtered by status ('open', 'done', or 'all') and optional priority."""
        tasks = query_tasks(db_path, status=status, priority=priority)
        return {"count": len(tasks), "tasks": tasks}

    @tool(args_schema=AddNoteInput)
    def add_note(title: str, content: str, tags: str = "") -> dict[str, Any]:
        """Save a new note with title, content, and optional comma-separated tags."""
        return create_note(db_path, title=title, content=content, tags=tags)

    @tool(args_schema=SearchNotesInput)
    def search_notes(keyword: str) -> dict[str, Any]:
        """Search saved notes by keyword across title, content, and tags."""
        notes = find_notes(db_path, keyword=keyword)
        return {"count": len(notes), "notes": notes}

    return [add_task, update_task, list_tasks, add_note, search_notes]
