"""Calendar: events, reminders, meetings, and sync-ups.

Both the developer (via the UI) and agents (via tools) create events. Uses
Postgres when available, otherwise a local JSON file so it works before Docker.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import db
from ..config import DATA_DIR

router = APIRouter(prefix="/api/calendar", tags=["calendar"])

_LOCAL_PATH = DATA_DIR / "events.json"

KINDS = {"reminder", "meeting", "sync", "session", "task"}


class EventIn(BaseModel):
    title: str
    starts_at: str  # ISO 8601, e.g. 2026-07-26T09:00
    kind: str = "reminder"
    description: str = ""
    ends_at: str | None = None
    created_by: str = "user"


def _local_load() -> list[dict]:
    if not _LOCAL_PATH.exists():
        return []
    try:
        return json.loads(_LOCAL_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def _local_save(rows: list[dict]) -> None:
    _LOCAL_PATH.write_text(json.dumps(rows, indent=2, default=str))


def add_event(
    title: str,
    starts_at: str,
    *,
    kind: str = "reminder",
    description: str = "",
    ends_at: str | None = None,
    created_by: str = "user",
) -> dict:
    """Create an event. Shared by the API and the agent tool executor."""
    if not title.strip():
        raise ValueError("title is required")
    if not starts_at.strip():
        raise ValueError("starts_at is required")
    if kind not in KINDS:
        kind = "reminder"

    if db.available():
        rows = db.query(
            """
            INSERT INTO events (title, description, starts_at, ends_at, kind, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (title, description, starts_at, ends_at, kind, created_by),
        )
        return rows[0]

    rows = _local_load()
    next_id = max([r["id"] for r in rows], default=0) + 1
    row = {
        "id": next_id,
        "title": title,
        "description": description,
        "starts_at": starts_at,
        "ends_at": ends_at,
        "kind": kind,
        "created_by": created_by,
    }
    rows.append(row)
    _local_save(rows)
    return row


def fetch_events() -> list[dict]:
    """All events, soonest first. Reused by agents to check the schedule."""
    if db.available():
        return db.query("SELECT * FROM events ORDER BY starts_at")
    return sorted(_local_load(), key=lambda e: str(e.get("starts_at", "")))


@router.get("")
def list_events() -> dict:
    backend = "postgres" if db.available() else "local-file"
    return {"events": fetch_events(), "backend": backend}


@router.post("")
def create_event(event: EventIn) -> dict:
    try:
        row = add_event(
            event.title,
            event.starts_at,
            kind=event.kind,
            description=event.description,
            ends_at=event.ends_at,
            created_by=event.created_by,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"event": row, "backend": "postgres" if db.available() else "local-file"}


@router.delete("/{event_id}")
def delete_event(event_id: int) -> dict:
    if db.available():
        db.query("DELETE FROM events WHERE id = %s", (event_id,))
    else:
        _local_save([r for r in _local_load() if r["id"] != event_id])
    return {"deleted": event_id}
