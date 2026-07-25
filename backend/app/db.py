"""Postgres access with graceful degradation.

If psycopg isn't installed or the database is unreachable, `available()`
returns False and callers fall back to local storage. The app never crashes
just because Docker isn't running yet.
"""
from __future__ import annotations

from typing import Any

from .config import DATABASE_URL

try:  # psycopg is optional at boot
    import psycopg
    from psycopg.rows import dict_row

    _HAVE_DRIVER = True
except Exception:  # pragma: no cover - driver missing
    psycopg = None  # type: ignore
    dict_row = None  # type: ignore
    _HAVE_DRIVER = False

_status: dict[str, Any] = {"available": False, "error": None, "initialized": False}


def _connect():
    if not _HAVE_DRIVER:
        raise RuntimeError("psycopg not installed")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=3)


def init() -> None:
    """Best-effort schema init. Records status; never raises."""
    if not _HAVE_DRIVER:
        _status.update(available=False, error="psycopg not installed")
        return
    try:
        with _connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS goals (
                    id          SERIAL PRIMARY KEY,
                    domain      TEXT NOT NULL,
                    detail      TEXT DEFAULT '',
                    priority    INTEGER DEFAULT 3,
                    created_at  TIMESTAMPTZ DEFAULT now()
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id          SERIAL PRIMARY KEY,
                    title       TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    starts_at   TIMESTAMPTZ NOT NULL,
                    ends_at     TIMESTAMPTZ,
                    kind        TEXT DEFAULT 'reminder',
                    created_by  TEXT DEFAULT 'user',
                    created_at  TIMESTAMPTZ DEFAULT now()
                );
                """
            )
            conn.commit()
        _status.update(available=True, error=None, initialized=True)
    except Exception as exc:  # pragma: no cover - db down
        _status.update(available=False, error=str(exc), initialized=False)


def available() -> bool:
    return bool(_status.get("available"))


def status() -> dict[str, Any]:
    return dict(_status)


def query(sql: str, params: tuple = ()) -> list[dict]:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        if cur.description:
            return list(cur.fetchall())
        conn.commit()
        return []
