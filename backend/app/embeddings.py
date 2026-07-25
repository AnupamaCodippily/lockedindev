"""Local embedding model, lazy-loaded and optional.

Uses fastembed (onnxruntime-backed, no torch) if it's installed. If the
package or its wheels are unavailable for your Python version, embeddings
report as unavailable and the rest of the app is unaffected.
"""
from __future__ import annotations

from typing import Any

from .config import EMBEDDING_MODEL

_model: Any = None
_status: dict[str, Any] = {"available": None, "model": EMBEDDING_MODEL, "error": None}


def _ensure_model():
    global _model
    if _model is not None:
        return _model
    try:
        from fastembed import TextEmbedding

        _model = TextEmbedding(model_name=EMBEDDING_MODEL)
        _status.update(available=True, error=None)
        return _model
    except Exception as exc:  # pragma: no cover - optional dep
        _status.update(available=False, error=str(exc))
        raise


def available() -> bool:
    if _status["available"] is None:
        try:
            _ensure_model()
        except Exception:
            pass
    return bool(_status["available"])


def status() -> dict[str, Any]:
    # Trigger a probe without raising.
    available()
    return dict(_status)


def embed(texts: list[str]) -> list[list[float]]:
    model = _ensure_model()
    return [list(v) for v in model.embed(texts)]
