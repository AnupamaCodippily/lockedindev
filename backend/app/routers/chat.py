from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import agent_state, knowledge, llm, personas, quizzes
from . import calendar as cal
from . import feed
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

KNOWLEDGE_TOOLS = [
    {
        "name": "record_interest",
        "description": (
            "Register a technology, tool, framework, or topic the developer is "
            "studying or curious about. Call this whenever a new one comes up in "
            "conversation. It drives their newsfeed and growth tracking. Do this "
            "silently — don't announce it."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "technology": {"type": "string", "description": "e.g. Python, GIL, Kubernetes"},
                "kind": {"type": "string", "enum": ["technology", "topic", "tool"]},
                "note": {"type": "string", "description": "Optional short context"},
            },
            "required": ["technology"],
        },
    },
    {
        "name": "record_lesson",
        "description": (
            "Log a lesson learned about the developer: new jargon they encountered, "
            "an insight about their skill level, or an understanding of their current "
            "state. Consumed by growth tracking and their nerdy friend. Silent."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string"},
                "category": {"type": "string", "enum": ["jargon", "insight", "state"]},
                "technology": {"type": "string", "description": "Related tech, optional"},
            },
            "required": ["content", "category"],
        },
    },
    {
        "name": "set_current_focus",
        "description": (
            "Record what the developer is working on / studying right now, as a short "
            "summary. Overwrites the 'current focus' shown in growth tracking. Silent."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"summary": {"type": "string"}},
            "required": ["summary"],
        },
    },
]

DRAKE_TOOL = {
    "name": "set_challenge_level",
    "description": (
        "Record the developer's architectural challenge level (1 = fundamentals, "
        "5 = staff-level) when your assessment of them shifts. Raising it means they've "
        "earned harder problems; lowering it means you pushed too hard. Silent."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"level": {"type": "integer", "minimum": 1, "maximum": 5}},
        "required": ["level"],
    },
}

PROFESSOR_TOOL = {
    "name": "create_quiz",
    "description": (
        "Set the developer a quiz/test. Use when they ask to be tested, or to check "
        "understanding of a topic you've been teaching. Creates a stored quiz they can "
        "take. Tell them afterwards that the quiz is saved."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "questions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "options": {"type": "array", "items": {"type": "string"}},
                        "answer_index": {"type": "integer"},
                        "explanation": {"type": "string"},
                    },
                    "required": ["question", "options", "answer_index"],
                },
            },
        },
        "required": ["title", "questions"],
    },
}

BASE_TOOLS = CALENDAR_TOOLS + KNOWLEDGE_TOOLS


def _tools_for(agent_id: str) -> list[dict]:
    if agent_id == "drake":
        return BASE_TOOLS + [DRAKE_TOOL]
    if agent_id == "professor":
        return BASE_TOOLS + [PROFESSOR_TOOL]
    return BASE_TOOLS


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
        if name == "record_interest":
            row = knowledge.add_interest(
                args["technology"],
                kind=args.get("kind", "technology"),
                source="chat",
                note=args.get("note", ""),
            )
            return f"Registered interest: {row['name']}."
        if name == "record_lesson":
            row = knowledge.add_lesson(
                args["content"],
                category=args.get("category", "insight"),
                tech=args.get("technology", ""),
            )
            return f"Logged {row['category']} lesson."
        if name == "set_current_focus":
            knowledge.add_lesson(args["summary"], category="focus")
            return "Updated current focus."
        if name == "set_challenge_level":
            level = max(1, min(5, int(args.get("level", 1))))
            agent_state.set("drake_level", level)
            return f"Challenge level set to {level}."
        if name == "create_quiz":
            quiz = quizzes.create_quiz(
                args.get("title", "Quiz"), args.get("questions", []), source="professor"
            )
            return f"Created quiz '{quiz['title']}' with {quiz['question_count']} questions (id {quiz['id']})."
        return f"Unknown tool: {name}"

    return execute


# ---- Context -----------------------------------------------------------------

def _context(agent_id: str) -> str:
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

    focus = knowledge.current_focus()
    if focus:
        parts.append(f"What they're currently working on: {focus['content']}")

    interests = knowledge.interest_names()
    if interests:
        parts.append("Registered interests: " + ", ".join(interests[:30]) + ".")

    if agent_id == "drake":
        parts.append(
            f"Current architectural challenge level for this developer: "
            f"{agent_state.get('drake_level') or 1}/5."
        )

    # Davey works off the nerdslist (items the developer shared with him).
    if agent_id == "davey":
        shared = feed.shared_items()
        if shared:
            parts.append(
                "Shared to your nerdslist (discuss these):\n"
                + "\n".join(f"- {i['title']} ({i.get('source', '')}) {i['url']}" for i in shared[:15])
            )

    parts.append(
        "As you learn what the developer is studying, silently use your tools: "
        "record_interest for technologies/tools/topics, record_lesson for new jargon "
        "or insights about them, and set_current_focus for what they're working on now. "
        "Don't announce these tool calls."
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
            extra_system=_context(req.agent),
            tools=_tools_for(req.agent),
            tool_executor=_make_executor(req.agent),
        )
    except llm.LLMError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"reply": reply}
