"""Per-technology newsfeed.

Refreshing runs a web search for each technology you're interested in (from
chats + goals) and stores links + previews — no AI summaries. Likes/dislikes
tune future searches; items can be shared to the nerdslist (Davey).
"""
from __future__ import annotations

import json
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import db, knowledge, llm
from ..config import DATA_DIR
from .goals import fetch_goals

router = APIRouter(prefix="/api/feed", tags=["feed"])

_PATH = DATA_DIR / "feed.json"
_MAX_TECHS_PER_REFRESH = 6


def _local_load() -> list[dict]:
    if not _PATH.exists():
        return []
    try:
        return json.loads(_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def _local_save(rows: list[dict]) -> None:
    _PATH.write_text(json.dumps(rows, indent=2, default=str))


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "")
    except ValueError:
        return ""


def all_items() -> list[dict]:
    if db.available():
        return db.query("SELECT * FROM feed_items ORDER BY id DESC")
    return list(reversed(_local_load()))


def _existing_urls() -> set[str]:
    return {i["url"] for i in all_items()}


def _insert(item: dict, technology: str) -> dict:
    source = item.get("source") or _domain(item["url"])
    if db.available():
        rows = db.query(
            """
            INSERT INTO feed_items (technology, title, url, source, preview, published_hint)
            VALUES (%s, %s, %s, %s, %s, %s) RETURNING *
            """,
            (technology, item["title"], item["url"], source,
             item.get("preview", ""), item.get("published", "")),
        )
        return rows[0]
    rows = _local_load()
    nid = max([r["id"] for r in rows], default=0) + 1
    row = {
        "id": nid,
        "technology": technology,
        "title": item["title"],
        "url": item["url"],
        "source": source,
        "preview": item.get("preview", ""),
        "published_hint": item.get("published", ""),
        "reaction": None,
        "shared_to": None,
    }
    rows.append(row)
    _local_save(rows)
    return row


def _prefs_for(technology: str) -> tuple[list[str], list[str]]:
    """Derive preferred / avoided sources from prior reactions on this tech."""
    prefer, avoid = [], []
    for it in all_items():
        if it.get("technology") != technology or not it.get("source"):
            continue
        if it.get("reaction") == "like":
            prefer.append(it["source"])
        elif it.get("reaction") == "dislike":
            avoid.append(it["source"])
    return prefer, avoid


def _technologies() -> list[str]:
    names = list(knowledge.interest_names())
    seen = {n.lower() for n in names}
    for g in fetch_goals():
        d = g.get("domain", "")
        if d and d.lower() not in seen:
            names.append(d)
            seen.add(d.lower())
    return names


# ---- Endpoints ---------------------------------------------------------------

class RefreshIn(BaseModel):
    technology: str | None = None


class ReactIn(BaseModel):
    reaction: str | None = None  # "like" | "dislike" | null


@router.get("")
def list_feed(technology: str | None = None) -> dict:
    items = all_items()
    if technology:
        items = [i for i in items if i.get("technology") == technology]
    return {
        "items": items,
        "technologies": _technologies(),
        "backend": "postgres" if db.available() else "local-file",
    }


@router.post("/refresh")
def refresh(body: RefreshIn) -> dict:
    techs = [body.technology] if body.technology else _technologies()
    if not techs:
        raise HTTPException(
            status_code=400,
            detail="No interests yet. Chat about a technology or add a goal first.",
        )
    techs = techs[:_MAX_TECHS_PER_REFRESH]

    existing = _existing_urls()
    added: list[dict] = []
    errors: list[str] = []
    for tech in techs:
        prefer, avoid = _prefs_for(tech)
        try:
            results = llm.web_search_news(tech, prefer=prefer, avoid=avoid)
        except llm.LLMError as exc:
            errors.append(f"{tech}: {exc}")
            continue
        for item in results:
            if item["url"] in existing:
                continue
            existing.add(item["url"])
            added.append(_insert(item, tech))

    return {"added": len(added), "items": added, "errors": errors}


@router.post("/{item_id}/react")
def react(item_id: int, body: ReactIn) -> dict:
    reaction = body.reaction if body.reaction in ("like", "dislike") else None
    if db.available():
        db.query("UPDATE feed_items SET reaction = %s WHERE id = %s", (reaction, item_id))
    else:
        rows = _local_load()
        for r in rows:
            if r["id"] == item_id:
                r["reaction"] = reaction
        _local_save(rows)
    return {"id": item_id, "reaction": reaction}


@router.post("/{item_id}/share")
def share(item_id: int) -> dict:
    if db.available():
        db.query("UPDATE feed_items SET shared_to = 'davey' WHERE id = %s", (item_id,))
    else:
        rows = _local_load()
        for r in rows:
            if r["id"] == item_id:
                r["shared_to"] = "davey"
        _local_save(rows)
    return {"id": item_id, "shared_to": "davey"}


def shared_items() -> list[dict]:
    return [i for i in all_items() if i.get("shared_to") == "davey"]
