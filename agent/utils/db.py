"""SQLite persistence layer for tasks and notes."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_WORKSPACE_DB = (
    Path(__file__).resolve().parent.parent.parent / "data" / "workspace.db"
)
DEFAULT_CHECKPOINT_DB = (
    Path(__file__).resolve().parent.parent.parent / "data" / "checkpoints.db"
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def ensure_workspace_db(db_path: Path = DEFAULT_WORKSPACE_DB) -> Path:
    """Initialize tasks and notes tables if they do not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'open',
                due_date TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()
    return db_path


def create_task(
    db_path: Path, title: str, priority: str = "medium", due_date: str | None = None
) -> dict[str, Any]:
    """Insert a new task and return the created record."""
    ensure_workspace_db(db_path)
    now = _utc_now()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            "INSERT INTO tasks (title, priority, status, due_date, created_at) VALUES (?, ?, 'open', ?, ?)",
            (title.strip(), priority, due_date, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def update_task_record(
    db_path: Path,
    task_id: int,
    status: str | None = None,
    priority: str | None = None,
) -> dict[str, Any]:
    """Update status and/or priority for a task ID."""
    ensure_workspace_db(db_path)
    fields: list[str] = []
    params: list[Any] = []
    if status is not None:
        fields.append("status = ?")
        params.append(status)
    if priority is not None:
        fields.append("priority = ?")
        params.append(priority)
    if not fields:
        return {"error": "Provide at least one of 'status' or 'priority' to update."}

    params.append(task_id)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?", params
        )
        conn.commit()
        if cur.rowcount == 0:
            return {"error": f"Task with id={task_id} was not found."}
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def query_tasks(
    db_path: Path, status: str = "open", priority: str | None = None
) -> list[dict[str, Any]]:
    """List tasks filtered by status and optional priority."""
    ensure_workspace_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []
    if status != "all":
        clauses.append("status = ?")
        params.append(status)
    if priority is not None:
        clauses.append("priority = ?")
        params.append(priority)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            f"SELECT * FROM tasks {where_sql} ORDER BY id DESC LIMIT 50", params
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_note(
    db_path: Path, title: str, content: str, tags: str = ""
) -> dict[str, Any]:
    """Insert a new note and return the created record."""
    ensure_workspace_db(db_path)
    now = _utc_now()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            "INSERT INTO notes (title, content, tags, created_at) VALUES (?, ?, ?, ?)",
            (title.strip(), content.strip(), tags.strip(), now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def find_notes(db_path: Path, keyword: str) -> list[dict[str, Any]]:
    """Search notes by keyword across title, content, and tags."""
    ensure_workspace_db(db_path)
    pattern = f"%{keyword.strip()}%"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT * FROM notes
            WHERE title LIKE ? OR content LIKE ? OR tags LIKE ?
            ORDER BY id DESC LIMIT 30
            """,
            (pattern, pattern, pattern),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
