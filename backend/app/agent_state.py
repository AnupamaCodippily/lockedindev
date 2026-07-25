"""Small persisted state for proactive agents.

Holds the last successful generation timestamps (so a restart doesn't
regenerate) and Drake's current challenge level. Local JSON file — always
available, survives restarts, no DB required.
"""
from __future__ import annotations

import json
from threading import Lock
from typing import Any

from .config import DATA_DIR

_PATH = DATA_DIR / "agent_state.json"
_lock = Lock()

_DEFAULTS: dict[str, Any] = {
    "drake_last": None,   # ISO timestamp of last Drake batch
    "juno_last": None,    # ISO timestamp of last Juno message
    "drake_level": 1,     # 1 = fundamentals ... 5 = staff-level
}


def load() -> dict[str, Any]:
    with _lock:
        if not _PATH.exists():
            return dict(_DEFAULTS)
        try:
            data = json.loads(_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return dict(_DEFAULTS)
    merged = dict(_DEFAULTS)
    merged.update({k: v for k, v in data.items() if k in _DEFAULTS})
    return merged


def save(patch: dict[str, Any]) -> dict[str, Any]:
    current = load()
    current.update({k: v for k, v in patch.items() if k in _DEFAULTS})
    with _lock:
        _PATH.write_text(json.dumps(current, indent=2, default=str))
    return current


def get(key: str) -> Any:
    return load().get(key)


def set(key: str, value: Any) -> None:
    save({key: value})
