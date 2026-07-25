from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import llm, personas
from . import calendar as cal
from .goals import fetch_goals

router = APIRouter(prefix="/api/chat", tags=["chat"])


# ---- Tools every agent can use ------------------------------------------------

CALENDAR_TOOLS = [
    {
        "name": "create_calendar_event",
        "description": (
            "Schedule an event, reminder, meeting, or sync-up on the developer's "
            "calendar. Use this whenever you agree on a time to do something, want "
            "to remind them, or set up a session. Interpret relative dates like "
            "'tomorrow' against the current date given in your context."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short title"},
                "starts_at": {
                    "type": "string",
                    "description": "ISO 8601 start, e.g. 2026-07-26T09:00",
                },
                "ends_at": {"type": "string", "description": "ISO 8601 end (optional)"},
                "kind": {
                    "type": "string",
                    "enum": ["reminder", "meeting", "sync", "session", "task"],
                },
                "description": {"type": "string", "description": "Optional details"},
            },
            "required": ["title", "starts_at", "kind"],
        },
    },
    {
        "name": "list_calendar_events",
        "description": (
            "List the developer's upcoming calendar events so you can reason about "
            "their schedule before proposing new times."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
]


def _make_executor(agent_id: str):
    def execute(name: str, args: dict) -> str:
        if name == "create_calendar_event":
            row = cal.add_event(
                args["title"],
                args["starts_at"],
                kind=args.get("kind", "reminder"),
                description=args.get("description", ""),
                ends_at=args.get("ends_at"),
                created_by=agent_id,
            )
            return (
                f"Created {row['kind']} '{row['title']}' at {row['starts_at']} "
                f"(id {row['id']})."
            )
        if name == "list_calendar_events":
            events = cal.fetch_events()
            if not events:
                return "No events scheduled."
            return "\n".join(
                f"- [{e['kind']}] {e['title']} @ {e['starts_at']}"
                + (f" (by {e.get('created_by')})" if e.get("created_by") else "")
                for e in events[:20]
            )
        return f"Unknown tool: {name}"

    return execute


# ---- Context -----------------------------------------------------------------

def _context() -> str:
    now = datetime.now().astimezone().isoformat(timespec="minutes")
    parts = [f"Current date and time: {now}."]
    goals = fetch_goals()
    if goals:
        lines = [
            f"- [P{g.get('priority', 3)}] {g['domain']}"
            + (f": {g['detail']}" if g.get("detail") else "")
            for g in goals
        ]
        parts.append(
            "The developer's current goals — the domains they want to become elite "
            "in (lower P = higher priority). Tailor toward these:\n" + "\n".join(lines)
        )
    return "\n\n".join(parts)


# ---- Endpoint ----------------------------------------------------------------

class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]
    model: str | None = None
    agent: str = "coach"


@router.post("")
def chat(req: ChatRequest) -> dict:
    if not req.messages:
        raise HTTPException(status_code=400, detail="messages cannot be empty")
    try:
        reply = llm.chat(
            [m.model_dump() for m in req.messages],
            model=req.model,
            system_override=personas.system_for(req.agent),
            extra_system=_context(),
            tools=CALENDAR_TOOLS,
            tool_executor=_make_executor(req.agent),
        )
    except llm.LLMError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"reply": reply}
