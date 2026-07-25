"""Local settings store for the model provider and app preferences.

Kept in a gitignored JSON file so the tool is usable before Postgres is up,
and so the API key never touches the database or version control.
"""
from __future__ import annotations

import json
from threading import Lock
from typing import Any

from .config import DEFAULT_MODEL, SETTINGS_PATH

_lock = Lock()

_DEFAULTS: dict[str, Any] = {
    "provider": "claude",
    "model": DEFAULT_MODEL,
    "api_key": "",
    "max_tokens": 4096,
    "system_prompt": (
        "You are the DevLockIn coach: a sharp, no-nonsense mentor helping a "
        "self-taught developer become elite in their chosen domain. Be direct, "
        "push for depth over surface answers, and always aim to reduce their "
        "reliance on AI by teaching the underlying reasoning."
    ),
}


def load() -> dict[str, Any]:
    with _lock:
        if not SETTINGS_PATH.exists():
            return dict(_DEFAULTS)
        try:
            data = json.loads(SETTINGS_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return dict(_DEFAULTS)
    merged = dict(_DEFAULTS)
    merged.update({k: v for k, v in data.items() if v is not None})
    return merged


def save(patch: dict[str, Any]) -> dict[str, Any]:
    current = load()
    for key, value in patch.items():
        if key in _DEFAULTS and value is not None:
            current[key] = value
    with _lock:
        SETTINGS_PATH.write_text(json.dumps(current, indent=2))
    return current


def public_view() -> dict[str, Any]:
    """Settings safe to send to the frontend — the API key is masked."""
    s = load()
    key = s.get("api_key") or ""
    return {
        "provider": s["provider"],
        "model": s["model"],
        "max_tokens": s["max_tokens"],
        "system_prompt": s["system_prompt"],
        "api_key_set": bool(key),
        "api_key_hint": (key[:6] + "…" + key[-4:]) if len(key) > 12 else "",
    }
