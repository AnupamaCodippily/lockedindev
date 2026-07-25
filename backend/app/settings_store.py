"""Local settings store for the model provider and app preferences.

Kept in a gitignored JSON file so the tool is usable before Postgres is up,
and so the API key never touches the database or version control.

Model selection is per-role (`models` map): a `default`, plus `agents`,
`search`, and `summaries`. `model_for(role)` resolves a role to a concrete
model id, falling back to `default`.
"""
from __future__ import annotations

import json
from threading import Lock
from typing import Any

from .config import DEFAULT_MODEL, SETTINGS_PATH

_lock = Lock()

# Cheap model for high-volume / low-stakes roles (search, summaries).
_CHEAP_MODEL = "claude-haiku-4-5"

DEFAULT_MODELS: dict[str, str] = {
    "default": DEFAULT_MODEL,   # fallback for any unset role
    "agents": DEFAULT_MODEL,    # chat agents (Coach, Professor, ...)
    "search": _CHEAP_MODEL,     # web-search scraping for the feed
    "summaries": _CHEAP_MODEL,  # future: summarization jobs
}

_DEFAULTS: dict[str, Any] = {
    "provider": "claude",
    "model": DEFAULT_MODEL,  # kept as an alias of models["default"] for back-compat
    "api_key": "",
    "max_tokens": 4096,
    "batching": True,  # queue heavy/LLM jobs instead of running them immediately
    "models": dict(DEFAULT_MODELS),
    "system_prompt": (
        "You are the DevLockIn coach: a sharp, no-nonsense mentor helping a "
        "self-taught developer become elite in their chosen domain. Be direct, "
        "push for depth over surface answers, and always aim to reduce their "
        "reliance on AI by teaching the underlying reasoning."
    ),
}


def _read_raw() -> dict[str, Any]:
    with _lock:
        if not SETTINGS_PATH.exists():
            return {}
        try:
            return json.loads(SETTINGS_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return {}


def load() -> dict[str, Any]:
    data = _read_raw()

    merged = dict(_DEFAULTS)
    merged["models"] = dict(DEFAULT_MODELS)

    for key, value in data.items():
        if value is None:
            continue
        if key == "models" and isinstance(value, dict):
            merged["models"].update({k: v for k, v in value.items() if v})
        elif key in _DEFAULTS:
            merged[key] = value

    # Backward-compat migration: seed the role map from older single-model
    # settings if this file predates per-role models.
    if "models" not in data:
        if data.get("model"):
            merged["models"]["default"] = data["model"]
            merged["models"]["agents"] = data["model"]
        if data.get("model2"):  # earlier stopgap for the search model
            merged["models"]["search"] = data["model2"]

    # Keep the legacy top-level `model` in sync with models["default"].
    merged["model"] = merged["models"].get("default", DEFAULT_MODEL)
    return merged


def save(patch: dict[str, Any]) -> dict[str, Any]:
    current = load()
    for key, value in patch.items():
        if key == "models" and isinstance(value, dict):
            current["models"].update({k: v for k, v in value.items() if v})
        elif key in _DEFAULTS and value is not None:
            current[key] = value
    current["model"] = current["models"].get("default", DEFAULT_MODEL)
    with _lock:
        SETTINGS_PATH.write_text(json.dumps(current, indent=2))
    return current


def model_for(role: str) -> str:
    models = load()["models"]
    return models.get(role) or models.get("default") or DEFAULT_MODEL


def public_view() -> dict[str, Any]:
    """Settings safe to send to the frontend — the API key is masked."""
    s = load()
    key = s.get("api_key") or ""
    return {
        "provider": s["provider"],
        "model": s["model"],
        "models": s["models"],
        "max_tokens": s["max_tokens"],
        "batching": s["batching"],
        "system_prompt": s["system_prompt"],
        "api_key_set": bool(key),
        "api_key_hint": (key[:6] + "…" + key[-4:]) if len(key) > 12 else "",
    }
