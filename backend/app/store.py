"""Generic db-or-local-file collection store.

Cuts the boilerplate for the several new tables (flashcards, reviews, quizzes,
jobs). Postgres when available; a local JSON file otherwise. JSON-valued
columns are stored as TEXT (json strings) so there's no driver-specific JSONB
adapter to worry about — callers json.dumps on write and json.loads on read.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from threading import Lock

from . import db
from .config import DATA_DIR


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, table: str, filename: str, order_by: str = "id"):
        self.table = table
        self.path = DATA_DIR / filename
        self.order_by = order_by
        self._lock = Lock()

    # --- local file backend ---
    def _lload(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            return json.loads(self.path.read_text())
        except (json.JSONDecodeError, OSError):
            return []

    def _lsave(self, rows: list[dict]) -> None:
        self.path.write_text(json.dumps(rows, indent=2, default=str))

    # --- api ---
    def add(self, values: dict) -> dict:
        if db.available():
            cols = list(values.keys())
            placeholders = ", ".join(["%s"] * len(cols))
            sql = (
                f"INSERT INTO {self.table} ({', '.join(cols)}) "
                f"VALUES ({placeholders}) RETURNING *"
            )
            return db.query(sql, tuple(values.values()))[0]
        with self._lock:
            rows = self._lload()
            nid = max([r["id"] for r in rows], default=0) + 1
            row = {"id": nid, **values}
            rows.append(row)
            self._lsave(rows)
            return row

    def all(self) -> list[dict]:
        if db.available():
            return db.query(f"SELECT * FROM {self.table} ORDER BY {self.order_by}")
        rows = sorted(self._lload(), key=lambda r: r.get("id", 0))
        if "desc" in self.order_by.lower():
            rows.reverse()
        return rows

    def get(self, row_id: int) -> dict | None:
        if db.available():
            rows = db.query(f"SELECT * FROM {self.table} WHERE id = %s", (row_id,))
            return rows[0] if rows else None
        return next((r for r in self._lload() if r["id"] == row_id), None)

    def update(self, row_id: int, patch: dict) -> dict | None:
        if not patch:
            return self.get(row_id)
        if db.available():
            sets = ", ".join(f"{k} = %s" for k in patch)
            rows = db.query(
                f"UPDATE {self.table} SET {sets} WHERE id = %s RETURNING *",
                (*patch.values(), row_id),
            )
            return rows[0] if rows else None
        with self._lock:
            rows = self._lload()
            found = None
            for r in rows:
                if r["id"] == row_id:
                    r.update(patch)
                    found = r
            self._lsave(rows)
            return found

    def delete(self, row_id: int) -> None:
        if db.available():
            db.query(f"DELETE FROM {self.table} WHERE id = %s", (row_id,))
            return
        with self._lock:
            self._lsave([r for r in self._lload() if r["id"] != row_id])

    def filter(self, **kw) -> list[dict]:
        return [r for r in self.all() if all(r.get(k) == v for k, v in kw.items())]
