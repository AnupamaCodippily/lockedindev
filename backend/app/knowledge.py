"""Lessons & interests captured from chats and tool usage.

Agents call the record_* tools during conversation, so this fills in as a
by-product of normal use — no separate extraction pass, no extra tokens.

Consumers: the Nerdy-friend agent (Davey) and the Growth view.

Postgres when available; local JSON file fallback otherwise.
"""
from __future__ import annotations

import json

from . import db
from .config import DATA_DIR

_PATH = DATA_DIR / "knowledge.json"

LESSON_CATEGORIES = {"jargon", "insight", "state", "focus"}


def _load() -> dict:
    if not _PATH.exists():
        return {"interests": [], "lessons": []}
    try:
        data = json.loads(_PATH.read_text())
        data.setdefault("interests", [])
        data.setdefault("lessons", [])
        return data
    except (json.JSONDecodeError, OSError):
        return {"interests": [], "lessons": []}


def _save(data: dict) -> None:
    _PATH.write_text(json.dumps(data, indent=2, default=str))


# ---- Interests ---------------------------------------------------------------

def add_interest(name: str, *, kind: str = "technology", source: str = "chat", note: str = "") -> dict:
    name = (name or "").strip()
    if not name:
        raise ValueError("name is required")

    if db.available():
        existing = db.query("SELECT * FROM interests WHERE lower(name) = lower(%s)", (name,))
        if existing:
            if note:
                db.query(
                    "UPDATE interests SET note = %s, updated_at = now() WHERE id = %s",
                    (note, existing[0]["id"]),
                )
            else:
                db.query("UPDATE interests SET updated_at = now() WHERE id = %s", (existing[0]["id"],))
            return existing[0]
        rows = db.query(
            "INSERT INTO interests (name, kind, source, note) VALUES (%s, %s, %s, %s) RETURNING *",
            (name, kind, source, note),
        )
        return rows[0]

    data = _load()
    for it in data["interests"]:
        if it["name"].lower() == name.lower():
            if note:
                it["note"] = note
            _save(data)
            return it
    nid = max([i.get("id", 0) for i in data["interests"]], default=0) + 1
    row = {"id": nid, "name": name, "kind": kind, "source": source, "note": note}
    data["interests"].append(row)
    _save(data)
    return row


def list_interests() -> list[dict]:
    if db.available():
        return db.query("SELECT * FROM interests ORDER BY updated_at DESC NULLS LAST, id DESC")
    return list(reversed(_load()["interests"]))


def delete_interest(interest_id: int) -> None:
    if db.available():
        db.query("DELETE FROM interests WHERE id = %s", (interest_id,))
        return
    data = _load()
    data["interests"] = [i for i in data["interests"] if i["id"] != interest_id]
    _save(data)


# ---- Lessons -----------------------------------------------------------------

def add_lesson(content: str, *, category: str = "insight", tech: str = "") -> dict:
    content = (content or "").strip()
    if not content:
        raise ValueError("content is required")
    if category not in LESSON_CATEGORIES:
        category = "insight"

    if db.available():
        rows = db.query(
            "INSERT INTO lessons (category, content, tech) VALUES (%s, %s, %s) RETURNING *",
            (category, content, tech),
        )
        return rows[0]

    data = _load()
    nid = max([l.get("id", 0) for l in data["lessons"]], default=0) + 1
    row = {"id": nid, "category": category, "content": content, "tech": tech}
    data["lessons"].append(row)
    _save(data)
    return row


def list_lessons(limit: int | None = None) -> list[dict]:
    if db.available():
        rows = db.query("SELECT * FROM lessons ORDER BY id DESC")
    else:
        rows = list(reversed(_load()["lessons"]))
    return rows[:limit] if limit else rows


def current_focus() -> dict | None:
    for lesson in list_lessons():
        if lesson.get("category") == "focus":
            return lesson
    return None


def interest_names() -> list[str]:
    return [i["name"] for i in list_interests()]
