from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import flashcards

router = APIRouter(prefix="/api/flashcards", tags=["flashcards"])


class CardIn(BaseModel):
    front: str
    back: str
    tech: str = ""
    source: str = "manual"


class ReviewIn(BaseModel):
    rating: str  # again | hard | good | easy


@router.get("")
def list_cards() -> dict:
    return {"cards": flashcards.list_cards()}


@router.get("/due")
def due() -> dict:
    return {"cards": flashcards.due_cards()}


@router.get("/stats")
def stats() -> dict:
    return flashcards.stats()


@router.post("")
def create(card: CardIn) -> dict:
    try:
        return {"card": flashcards.create(card.front, card.back, tech=card.tech, source=card.source)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{card_id}/review")
def review(card_id: int, body: ReviewIn) -> dict:
    try:
        card = flashcards.review(card_id, body.rating)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not card:
        raise HTTPException(status_code=404, detail="card not found")
    return {"card": card}


@router.delete("/{card_id}")
def delete(card_id: int) -> dict:
    flashcards.delete(card_id)
    return {"deleted": card_id}
