"""Pydantic input schemas for Task & Note tools."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

PriorityLevel = Literal["low", "medium", "high"]
TaskStatus = Literal["open", "done"]


class AddTaskInput(BaseModel):
    """Input schema for creating a new task."""

    title: str = Field(..., min_length=1, description="Short actionable task title.")
    priority: PriorityLevel = Field(default="medium", description="Task priority level.")
    due_date: str | None = Field(
        default=None, description="Optional due date in YYYY-MM-DD format."
    )


class UpdateTaskInput(BaseModel):
    """Input schema for updating an existing task's status or priority."""

    task_id: int = Field(..., ge=1, description="Numeric ID of the task to update.")
    status: TaskStatus | None = Field(default=None, description="New status: open or done.")
    priority: PriorityLevel | None = Field(default=None, description="New priority level.")


class ListTasksInput(BaseModel):
    """Input schema for filtering tasks."""

    status: TaskStatus | Literal["all"] = Field(
        default="open", description="Filter by status ('open', 'done', or 'all')."
    )
    priority: PriorityLevel | None = Field(
        default=None, description="Optional priority filter."
    )


class AddNoteInput(BaseModel):
    """Input schema for saving a new note."""

    title: str = Field(..., min_length=1, description="Concise note title.")
    content: str = Field(..., min_length=1, description="Note body text.")
    tags: str = Field(
        default="", description="Comma-separated tags (e.g. 'backend,langgraph')."
    )


class SearchNotesInput(BaseModel):
    """Input schema for searching saved notes."""

    keyword: str = Field(
        ..., min_length=1, description="Keyword to match in note title, content, or tags."
    )
