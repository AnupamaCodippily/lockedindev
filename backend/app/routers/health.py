from __future__ import annotations

from fastapi import APIRouter

from .. import db, embeddings, settings_store

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health() -> dict:
    cfg = settings_store.load()
    return {
        "status": "ok",
        "model_configured": bool(cfg.get("api_key")),
        "provider": cfg.get("provider"),
        "model": cfg.get("model"),
        "database": db.status(),
        "embeddings": embeddings.status(),
    }
