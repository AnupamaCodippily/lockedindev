from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import quizzes

router = APIRouter(prefix="/api/quizzes", tags=["quizzes"])


class QuestionIn(BaseModel):
    question: str
    options: list[str]
    answer_index: int = 0
    explanation: str = ""


class QuizIn(BaseModel):
    title: str = "Quiz"
    questions: list[QuestionIn]
    source: str = "manual"


class AttemptIn(BaseModel):
    answers: list[int | None]


@router.get("")
def list_quizzes() -> dict:
    return {"quizzes": quizzes.list_quizzes()}


@router.get("/{quiz_id}")
def get_quiz(quiz_id: int) -> dict:
    quiz = quizzes.get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="quiz not found")
    return quiz


@router.post("")
def create_quiz(body: QuizIn) -> dict:
    quiz = quizzes.create_quiz(
        body.title, [q.model_dump() for q in body.questions], source=body.source
    )
    return {"quiz": quiz}


@router.post("/{quiz_id}/attempt")
def attempt(quiz_id: int, body: AttemptIn) -> dict:
    result = quizzes.record_attempt(quiz_id, body.answers)
    if result is None:
        raise HTTPException(status_code=404, detail="quiz not found")
    return result


@router.delete("/{quiz_id}")
def delete_quiz(quiz_id: int) -> dict:
    quizzes.delete_quiz(quiz_id)
    return {"deleted": quiz_id}
