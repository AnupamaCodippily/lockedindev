from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import agents_gen, db
from .config import FRONTEND_ORIGINS
from .routers import (
    calendar,
    chat,
    drills,
    feed,
    flashcards,
    goals,
    health,
    inbox,
    jobs,
    knowledge,
    quizzes,
    settings,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Best-effort DB init; never blocks startup.
    db.init()
    # Kick off any due proactive generation (guarded by persisted timestamps,
    # so a restart won't regenerate). Runs in background threads.
    try:
        agents_gen.maybe_generate_async()
    except Exception:
        pass
    yield


app = FastAPI(title="DevLockIn", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(settings.router)
app.include_router(chat.router)
app.include_router(goals.router)
app.include_router(calendar.router)
app.include_router(knowledge.router)
app.include_router(feed.router)
app.include_router(inbox.router)
app.include_router(flashcards.router)
app.include_router(quizzes.router)
app.include_router(jobs.router)
app.include_router(drills.router)


@app.get("/")
def root() -> dict:
    return {"app": "DevLockIn", "docs": "/docs", "health": "/api/health"}
