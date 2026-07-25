"""Job queue for heavy / token-spending operations.

When batching is ON (default) an action enqueues a *pending* job; the user
picks which to run from the Job Queue UI. When OFF, the job runs immediately.
Handlers are LLM-backed (summaries model by default).
"""
from __future__ import annotations

import json
import threading

from . import flashcards, knowledge, llm, quizzes, settings_store
from .store import Store, now_iso

jobs = Store("jobs", "jobs.json", order_by="id DESC")

_lock = threading.Lock()
_running: set[int] = set()

# Human-facing labels for the queue UI.
KINDS = {
    "summarize_interests": "Summarize → interests",
    "export_flashcards": "Export → flashcards",
    "export_quiz": "Export → quiz",
}


def _transcript(payload: dict) -> str:
    lines = []
    for m in payload.get("messages", []):
        role = "Developer" if m.get("role") == "user" else "Agent"
        lines.append(f"{role}: {m.get('content', '')}")
    return "\n\n".join(lines).strip() or "(empty conversation)"


# ---- Handlers ----------------------------------------------------------------

def _h_summarize_interests(payload: dict) -> str:
    prompt = (
        "From the conversation below, extract the technologies/topics discussed and a "
        "1-2 sentence summary of what the developer worked on or learned. "
        'Return ONLY JSON: {"interests": ["..."], "summary": "..."}.\n\n'
        + _transcript(payload)
    )
    data = llm._extract_json_object(
        llm.generate(prompt, system="You extract structured learning signals. Output only JSON.")
    )
    n = 0
    for t in data.get("interests", []) or []:
        if isinstance(t, str) and t.strip():
            knowledge.add_interest(t.strip(), source="chat")
            n += 1
    if data.get("summary"):
        knowledge.add_lesson(str(data["summary"]).strip(), category="state")
    return f"Saved {n} interest(s) and a summary."


def _h_export_flashcards(payload: dict) -> str:
    agent = payload.get("agent", "chat")
    prompt = (
        "Create up to 10 flashcards from the conversation below, capturing the key "
        "facts, jargon, and question/answer pairs worth remembering. "
        'Return ONLY a JSON array of {"front": "...", "back": "...", "tech": "..."}. '
        "Keep fronts as questions/prompts and backs concise.\n\n" + _transcript(payload)
    )
    items = llm._extract_json_array(
        llm.generate(prompt, system="You make high-quality study flashcards. Output only JSON.")
    )
    n = 0
    for it in items:
        if isinstance(it, dict) and it.get("front") and it.get("back"):
            flashcards.create(
                str(it["front"]), str(it["back"]),
                tech=str(it.get("tech", "")), source=agent,
            )
            n += 1
    return f"Created {n} flashcard(s)."


def _h_export_quiz(payload: dict) -> str:
    prompt = (
        "Create a quiz of up to 8 multiple-choice questions from the conversation below. "
        'Return ONLY JSON: {"title": "...", "questions": [{"question": "...", '
        '"options": ["...","..."], "answer_index": 0, "explanation": "..."}]}.\n\n'
        + _transcript(payload)
    )
    data = llm._extract_json_object(
        llm.generate(prompt, system="You write fair multiple-choice quizzes. Output only JSON.")
    )
    quiz = quizzes.create_quiz(
        data.get("title", "Quiz"), data.get("questions", []) or [], source="export"
    )
    return f"Created quiz '{quiz['title']}' with {quiz['question_count']} question(s)."


_HANDLERS = {
    "summarize_interests": _h_summarize_interests,
    "export_flashcards": _h_export_flashcards,
    "export_quiz": _h_export_quiz,
}


# ---- Queue -------------------------------------------------------------------

def _label(kind: str, payload: dict) -> str:
    base = KINDS.get(kind, kind)
    agent = payload.get("agent")
    return f"{base} ({agent})" if agent else base


def enqueue(kind: str, payload: dict) -> dict:
    if kind not in _HANDLERS:
        raise ValueError(f"unknown job kind: {kind}")
    job = jobs.add(
        {
            "kind": kind,
            "label": _label(kind, payload),
            "status": "pending",
            "payload": json.dumps(payload),
            "result": "",
            "error": "",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
    )
    if not settings_store.load().get("batching", True):
        run_job(job["id"])  # run immediately (synchronous)
        return jobs.get(job["id"]) or job
    return job


def run_job(job_id: int) -> None:
    job = jobs.get(job_id)
    if not job or job.get("status") == "running":
        return
    jobs.update(job_id, {"status": "running", "updated_at": now_iso()})
    try:
        payload = job.get("payload")
        payload = json.loads(payload) if isinstance(payload, str) else (payload or {})
        result = _HANDLERS[job["kind"]](payload)
        jobs.update(job_id, {"status": "done", "result": result, "error": "", "updated_at": now_iso()})
    except Exception as exc:  # never crash the worker
        jobs.update(job_id, {"status": "error", "error": str(exc), "updated_at": now_iso()})


def _run_bg(job_id: int) -> None:
    try:
        run_job(job_id)
    finally:
        with _lock:
            _running.discard(job_id)


def run_selected(ids: list[int]) -> list[dict]:
    for jid in ids:
        job = jobs.get(jid)
        if not job or job.get("status") in ("running", "done"):
            continue
        with _lock:
            if jid in _running:
                continue
            _running.add(jid)
        threading.Thread(target=_run_bg, args=(jid,), daemon=True).start()
    return jobs.all()


def list_jobs() -> list[dict]:
    return jobs.all()


def delete_job(job_id: int) -> None:
    jobs.delete(job_id)
