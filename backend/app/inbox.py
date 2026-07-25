"""Inbox for agent-initiated (proactive) messages.

Juno and Drake push messages here; the Chat UI polls it, shows unread bubbles,
and merges the messages into the relevant agent's conversation.

Postgres when available; local JSON file fallback otherwise.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import db
from .config import DATA_DIR

_PATH = DATA_DIR / "inbox.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _local_load() -> list[dict]:
    if not _PATH.exists():
        return []
    try:
        return json.loads(_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def _local_save(rows: list[dict]) -> None:
    _PATH.write_text(json.dumps(rows, indent=2, default=str))


def add_message(agent: str, content: str) -> dict:
    content = (content or "").strip()
    if not content:
        raise ValueError("content is required")
    if db.available():
        rows = db.query(
            "INSERT INTO inbox (agent, content, read) VALUES (%s, %s, false) RETURNING *",
            (agent, content),
        )
        return rows[0]
    rows = _local_load()
    nid = max([r["id"] for r in rows], default=0) + 1
    row = {"id": nid, "agent": agent, "content": content, "read": False, "created_at": _now()}
    rows.append(row)
    _local_save(rows)
    return row


def list_messages() -> list[dict]:
    if db.available():
        return db.query("SELECT * FROM inbox ORDER BY id")
    return _local_load()


def unread_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for m in list_messages():
        if not m.get("read"):
            counts[m["agent"]] = counts.get(m["agent"], 0) + 1
    return counts


def mark_read(agent: str | None = None) -> None:
    if db.available():
        if agent:
            db.query("UPDATE inbox SET read = true WHERE agent = %s", (agent,))
        else:
            db.query("UPDATE inbox SET read = true")
        return
    rows = _local_load()
    for m in rows:
        if agent is None or m["agent"] == agent:
            m["read"] = True
    _local_save(rows)
