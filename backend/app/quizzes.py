"""Quiz store. API-first (no UI yet) so the Professor can set tests.

A quiz has a title and a list of multiple-choice questions. Question options
are stored as a JSON string for driver-agnostic storage.
"""
from __future__ import annotations

import json

from . import flashcards
from .store import Store, now_iso

quizzes = Store("quizzes", "quizzes.json")
questions = Store("quiz_questions", "quiz_questions.json")
attempts = Store("quiz_attempts", "quiz_attempts.json", order_by="id DESC")


def create_quiz(title: str, items: list[dict], *, source: str = "professor") -> dict:
    title = (title or "Quiz").strip()
    quiz = quizzes.add({"title": title, "source": source, "created_at": now_iso()})
    saved = []
    for q in items:
        if not isinstance(q, dict) or not q.get("question"):
            continue
        opts = q.get("options") or []
        if not isinstance(opts, list) or len(opts) < 2:
            continue
        try:
            answer_index = int(q.get("answer_index", 0))
        except (TypeError, ValueError):
            answer_index = 0
        answer_index = max(0, min(len(opts) - 1, answer_index))
        row = questions.add(
            {
                "quiz_id": quiz["id"],
                "question": str(q["question"]).strip(),
                "options": json.dumps([str(o) for o in opts]),
                "answer_index": answer_index,
                "explanation": str(q.get("explanation", "")).strip(),
            }
        )
        saved.append(row)
    return {**quiz, "question_count": len(saved)}


def _hydrate_question(row: dict) -> dict:
    opts = row.get("options")
    if isinstance(opts, str):
        try:
            opts = json.loads(opts)
        except json.JSONDecodeError:
            opts = []
    return {**row, "options": opts}


def list_quizzes() -> list[dict]:
    counts: dict[int, int] = {}
    for q in questions.all():
        counts[q["quiz_id"]] = counts.get(q["quiz_id"], 0) + 1

    att_count: dict[int, int] = {}
    best_pct: dict[int, int] = {}
    for a in attempts.all():
        qid = a["quiz_id"]
        att_count[qid] = att_count.get(qid, 0) + 1
        total = a.get("total") or 0
        pct = round(100 * (a.get("score") or 0) / total) if total else 0
        best_pct[qid] = max(best_pct.get(qid, 0), pct)

    return [
        {
            **qz,
            "question_count": counts.get(qz["id"], 0),
            "attempt_count": att_count.get(qz["id"], 0),
            "best_pct": best_pct.get(qz["id"]),
        }
        for qz in quizzes.all()
    ]


def get_quiz(quiz_id: int) -> dict | None:
    quiz = quizzes.get(quiz_id)
    if not quiz:
        return None
    qs = [_hydrate_question(q) for q in questions.filter(quiz_id=quiz_id)]
    return {**quiz, "questions": qs}


def delete_quiz(quiz_id: int) -> None:
    for q in questions.filter(quiz_id=quiz_id):
        questions.delete(q["id"])
    for a in attempts.filter(quiz_id=quiz_id):
        attempts.delete(a["id"])
    quizzes.delete(quiz_id)


def record_attempt(quiz_id: int, answers: list) -> dict | None:
    """Score an attempt, log it, and turn each miss into a flashcard."""
    quiz = get_quiz(quiz_id)
    if not quiz:
        return None

    tech = quiz["title"][:60]
    results = []
    score = 0
    cards_created = 0
    for i, q in enumerate(quiz["questions"]):
        your = answers[i] if i < len(answers) else None
        try:
            your = int(your) if your is not None else None
        except (TypeError, ValueError):
            your = None
        correct_index = q.get("answer_index", 0)
        is_correct = your == correct_index
        if is_correct:
            score += 1
        else:
            opts = q.get("options") or []
            correct_text = opts[correct_index] if 0 <= correct_index < len(opts) else ""
            back = correct_text
            if q.get("explanation"):
                back = f"{correct_text} — {q['explanation']}" if correct_text else q["explanation"]
            if back:
                flashcards.create(q["question"], back, tech=tech, source="quiz")
                cards_created += 1
        results.append(
            {
                "question": q["question"],
                "options": q.get("options") or [],
                "your_index": your,
                "correct_index": correct_index,
                "correct": is_correct,
                "explanation": q.get("explanation", ""),
            }
        )

    total = len(quiz["questions"])
    attempts.add(
        {
            "quiz_id": quiz_id,
            "score": score,
            "total": total,
            "answers": json.dumps(answers),
            "created_at": now_iso(),
        }
    )
    return {"score": score, "total": total, "results": results, "cards_created": cards_created}
