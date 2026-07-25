from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import jobs

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


class Message(BaseModel):
    role: str
    content: str


class EnqueueIn(BaseModel):
    kind: str
    agent: str | None = None
    messages: list[Message] = []
    title: str | None = None


class RunIn(BaseModel):
    ids: list[int]


@router.get("")
def list_jobs() -> dict:
    return {"jobs": jobs.list_jobs()}


@router.post("")
def enqueue(body: EnqueueIn) -> dict:
    payload = {
        "agent": body.agent,
        "messages": [m.model_dump() for m in body.messages],
    }
    if body.title:
        payload["title"] = body.title
    try:
        job = jobs.enqueue(body.kind, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"job": job, "jobs": jobs.list_jobs()}


@router.post("/run")
def run(body: RunIn) -> dict:
    return {"jobs": jobs.run_selected(body.ids)}


@router.delete("/{job_id}")
def delete(job_id: int) -> dict:
    jobs.delete_job(job_id)
    return {"deleted": job_id}
