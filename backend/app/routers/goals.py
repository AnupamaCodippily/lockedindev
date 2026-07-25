"""Goals: domains of expertise the developer wants to master.

Uses Postgres when available, otherwise a local JSON file so the feature works
before Docker is running.
"""
from __future__ import annotations

import json
from itertools import count

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import db
from ..config import DATA_DIR

router = APIRouter(prefix="/api/goals", tags=["goals"])

_LOCAL_PATH = DATA_DIR / "goals.json"
_local_id = count(1)


class GoalIn(BaseModel):
    domain: str
    detail: str = ""
    priority: int = 3


def _local_load() -> list[dict]:
    if not _LOCAL_PATH.exists():
        return []
    try:
        return json.loads(_LOCAL_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def _local_save(rows: list[dict]) -> None:
    _LOCAL_PATH.write_text(json.dumps(rows, indent=2, default=str))


def fetch_goals() -> list[dict]:
    """Plain goals loader (no request needed) — reused by the chat coach."""
    if db.available():
        return db.query("SELECT * FROM goals ORDER BY priority, created_at")
    return sorted(_local_load(), key=lambda g: g.get("priority", 3))


@router.get("")
def list_goals() -> dict:
    if db.available():
        rows = db.query("SELECT * FROM goals ORDER BY priority, created_at")
        return {"goals": rows, "backend": "postgres"}
    return {"goals": _local_load(), "backend": "local-file"}


@router.post("")
def create_goal(goal: GoalIn) -> dict:
    if not goal.domain.strip():
        raise HTTPException(status_code=400, detail="domain is required")
    if db.available():
        rows = db.query(
            "INSERT INTO goals (domain, detail, priority) VALUES (%s, %s, %s) RETURNING *",
            (goal.domain, goal.detail, goal.priority),
        )
        return {"goal": rows[0], "backend": "postgres"}
    rows = _local_load()
    existing = max([r["id"] for r in rows], default=0)
    row = {"id": existing + 1, **goal.model_dump()}
    rows.append(row)
    _local_save(rows)
    return {"goal": row, "backend": "local-file"}


@router.delete("/{goal_id}")
def delete_goal(goal_id: int) -> dict:
    if db.available():
        db.query("DELETE FROM goals WHERE id = %s", (goal_id,))
        return {"deleted": goal_id, "backend": "postgres"}
    rows = [r for r in _local_load() if r["id"] != goal_id]
    _local_save(rows)
    return {"deleted": goal_id, "backend": "local-file"}
