"""SQLite storage. Every query is parameterised."""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

CATEGORIES = ("Electrical", "Mechanical", "Sensor", "Unknown")
PRIORITIES = ("Low", "Medium", "High")

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS assessments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint    TEXT NOT NULL,
    equipment_id TEXT,
    category     TEXT NOT NULL CHECK (category IN {CATEGORIES}),
    priority     TEXT NOT NULL CHECK (priority IN {PRIORITIES}),
    reasoning    TEXT NOT NULL,
    model        TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assessments_equipment ON assessments (equipment_id);
"""


def default_path() -> str:
    return os.getenv("DATABASE_PATH", "maintenance.db")


def _connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


def save(path: str, *, complaint: str, equipment_id: str | None, category: str,
         priority: str, reasoning: str, model: str) -> dict:
    record = {
        "complaint": complaint,
        "equipment_id": equipment_id,
        "category": category,
        "priority": priority,
        "reasoning": reasoning,
        "model": model,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    with closing(_connect(path)) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO assessments (complaint, equipment_id, category, priority,"
            " reasoning, model, created_at) VALUES (:complaint, :equipment_id,"
            " :category, :priority, :reasoning, :model, :created_at)",
            record,
        )
    return {"id": cursor.lastrowid, **record}


def history(path: str, equipment_id: str, limit: int = 5) -> list[dict]:
    with closing(_connect(path)) as conn:
        rows = conn.execute(
            "SELECT complaint, category, priority, created_at FROM assessments"
            " WHERE equipment_id = ? ORDER BY id DESC LIMIT ?",
            (equipment_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def recent(path: str, limit: int = 50) -> list[dict]:
    with closing(_connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM assessments ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]
