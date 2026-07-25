from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from .. import agents_gen, inbox

router = APIRouter(prefix="/api/inbox", tags=["inbox"])


class ReadIn(BaseModel):
    agent: str | None = None


class GenerateIn(BaseModel):
    agent: str


@router.get("")
def get_inbox() -> dict:
    # Trigger any due proactive generation in the background (guarded).
    agents_gen.maybe_generate_async()
    return {"messages": inbox.list_messages(), "unread": inbox.unread_counts()}


@router.post("/read")
def mark_read(body: ReadIn) -> dict:
    inbox.mark_read(body.agent)
    return {"unread": inbox.unread_counts()}


@router.post("/generate")
def generate(body: GenerateIn) -> dict:
    created = agents_gen.generate_now(body.agent)
    return {
        "created": created,
        "messages": inbox.list_messages(),
        "unread": inbox.unread_counts(),
    }
