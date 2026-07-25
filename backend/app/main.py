from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import db
from .config import FRONTEND_ORIGINS
from .routers import calendar, chat, goals, health, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Best-effort DB init; never blocks startup.
    db.init()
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


@app.get("/")
def root() -> dict:
    return {"app": "DevLockIn", "docs": "/docs", "health": "/api/health"}
