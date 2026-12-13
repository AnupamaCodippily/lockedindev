from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from .. import drills

router = APIRouter(prefix="/api/drills", tags=["drills"])

GITLAB_URL = os.getenv("GITLAB_URL", "http://localhost:8929")
AWS_ENDPOINT = os.getenv("AWS_EMULATOR_URL", "http://localhost:4566")


class AttemptIn(BaseModel):
    item_id: str
    response: dict = {}
    elapsed_sec: float
    mode: str = "day"


class ResetIn(BaseModel):
    keep_start: bool = False


@router.get("/meta")
def meta() -> dict:
    s = drills.stats()
    return {"today_day": s["today_day"], "days": s["days"], "redo_count": s["redo_count"],
            "skills": drills.skills(),
            "lab": {"gitlab": GITLAB_URL, "group": f"{GITLAB_URL}/drills", "aws": AWS_ENDPOINT}}


@router.get("/session")
def session(mode: str = "day", day: int | None = None, n: int = 12, skill: str | None = None) -> dict:
    if mode not in ("day", "speed", "redo"):
        raise HTTPException(400, "mode must be day | speed | redo")
    return {"mode": mode, "items": drills.session(mode, day=day, n=max(1, min(n, 50)), skill=skill)}


@router.post("/attempt")
def attempt(body: AttemptIn) -> dict:
    res = drills.record_attempt(body.item_id, body.response, body.elapsed_sec, body.mode)
    if res is None:
        raise HTTPException(404, "unknown drill item")
    return res


@router.get("/key/{item_id}")
def key(item_id: str) -> dict:
    res = drills.answer_key(item_id)
    if res is None:
        raise HTTPException(404, "no early key for this item")
    return res


@router.get("/stats")
def stats() -> dict:
    return drills.stats()


@router.get("/export.csv", response_class=PlainTextResponse)
def export() -> PlainTextResponse:
    return PlainTextResponse(drills.export_csv(), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=drill_attempts.csv"})


@router.post("/reset")
def reset(body: ResetIn) -> dict:
    drills.reset(body.keep_start)
    return {"ok": True}
