"""Flashcards with spaced repetition (SM-2), review history, and stats.

Ratings: again | hard | good | easy.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from .store import Store, now_iso

cards = Store("flashcards", "flashcards.json")
reviews = Store("card_reviews", "card_reviews.json")

RATINGS = {"again", "hard", "good", "easy"}
_MIN_EASE = 1.3


def _parse(ts: str | None) -> datetime:
    if not ts:
        return datetime.now(timezone.utc)
    try:
        d = datetime.fromisoformat(str(ts))
    except ValueError:
        return datetime.now(timezone.utc)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def create(front: str, back: str, *, tech: str = "", source: str = "manual") -> dict:
    front, back = front.strip(), back.strip()
    if not front or not back:
        raise ValueError("front and back are required")
    return cards.add(
        {
            "front": front,
            "back": back,
            "tech": tech,
            "source": source,
            "ease": 2.5,
            "interval": 0,
            "reps": 0,
            "lapses": 0,
            "due_at": now_iso(),
            "last_reviewed": None,
            "created_at": now_iso(),
        }
    )


def list_cards() -> list[dict]:
    return cards.all()


def due_cards() -> list[dict]:
    now = datetime.now(timezone.utc)
    due = [c for c in cards.all() if _parse(c.get("due_at")) <= now]
    due.sort(key=lambda c: _parse(c.get("due_at")))
    return due


def delete(card_id: int) -> None:
    cards.delete(card_id)


def review(card_id: int, rating: str) -> dict | None:
    if rating not in RATINGS:
        raise ValueError("invalid rating")
    card = cards.get(card_id)
    if not card:
        return None

    ease = float(card.get("ease", 2.5))
    interval = int(card.get("interval", 0))
    reps = int(card.get("reps", 0))
    lapses = int(card.get("lapses", 0))

    if rating == "again":
        reps = 0
        interval = 0  # due again today
        lapses += 1
        ease = max(_MIN_EASE, ease - 0.2)
    elif rating == "hard":
        interval = max(1, round(interval * 1.2)) if interval else 1
        ease = max(_MIN_EASE, ease - 0.15)
        reps += 1
    elif rating == "good":
        interval = 1 if reps == 0 else 6 if reps == 1 else round(interval * ease)
        reps += 1
    else:  # easy
        interval = 4 if reps == 0 else round(max(interval, 1) * ease * 1.3)
        ease += 0.15
        reps += 1

    due_at = (datetime.now(timezone.utc) + timedelta(days=interval)).isoformat()
    updated = cards.update(
        card_id,
        {
            "ease": round(ease, 2),
            "interval": interval,
            "reps": reps,
            "lapses": lapses,
            "due_at": due_at,
            "last_reviewed": now_iso(),
        },
    )
    reviews.add(
        {
            "card_id": card_id,
            "rating": rating,
            "correct": rating != "again",
            "tech": card.get("tech", ""),
            "reviewed_at": now_iso(),
        }
    )
    return updated


def stats() -> dict:
    all_cards = cards.all()
    all_reviews = reviews.all()
    now = datetime.now(timezone.utc)

    total_reviews = len(all_reviews)
    correct = sum(1 for r in all_reviews if r.get("correct"))
    accuracy = round(100 * correct / total_reviews) if total_reviews else 0

    # Per-tech accuracy → weaknesses (worst first, min 2 reviews).
    by_tech: dict[str, list[int]] = defaultdict(list)
    for r in all_reviews:
        by_tech[r.get("tech") or "untagged"].append(1 if r.get("correct") else 0)
    weaknesses = [
        {
            "tech": tech,
            "accuracy": round(100 * sum(v) / len(v)),
            "reviews": len(v),
        }
        for tech, v in by_tech.items()
        if len(v) >= 2
    ]
    weaknesses.sort(key=lambda x: x["accuracy"])

    # Reviews per day for the last 14 days (pattern/streak).
    per_day: dict[str, int] = defaultdict(int)
    for r in all_reviews:
        per_day[_parse(r.get("reviewed_at")).date().isoformat()] += 1
    history = [
        {"date": (now - timedelta(days=i)).date().isoformat(),
         "count": per_day.get((now - timedelta(days=i)).date().isoformat(), 0)}
        for i in range(13, -1, -1)
    ]

    # Cards that trip you up most.
    leeches = sorted(
        [c for c in all_cards if int(c.get("lapses", 0)) > 0],
        key=lambda c: int(c.get("lapses", 0)),
        reverse=True,
    )[:5]

    return {
        "total_cards": len(all_cards),
        "due": len(due_cards()),
        "total_reviews": total_reviews,
        "accuracy": accuracy,
        "weaknesses": weaknesses,
        "history": history,
        "leeches": [
            {"id": c["id"], "front": c["front"], "lapses": c.get("lapses", 0),
             "tech": c.get("tech", "")}
            for c in leeches
        ],
    }
