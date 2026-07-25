from __future__ import annotations

from fastapi import APIRouter

from .. import knowledge

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("")
def get_knowledge() -> dict:
    return {
        "focus": knowledge.current_focus(),
        "interests": knowledge.list_interests(),
        "lessons": knowledge.list_lessons(),
    }


@router.delete("/interests/{interest_id}")
def delete_interest(interest_id: int) -> dict:
    knowledge.delete_interest(interest_id)
    return {"deleted": interest_id}
