"""Runtime configuration for the DevLockIn backend.

Everything here is intentionally simple and local-first. Secrets (like your
model-provider API key) live in a gitignored JSON file managed by
`settings_store`, never in the database and never in the repo.
"""
from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is a convenience, not a hard requirement
    pass

# backend/app/config.py -> backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Where runtime settings (including the model API key) are persisted.
SETTINGS_PATH = DATA_DIR / "settings.json"

# Postgres connection. Matches docker-compose.yml defaults. The backend boots
# fine if this is unreachable — DB-backed features just stay disabled.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://devlockin:devlockin@localhost:5432/devlockin",
)

# Default local embedding model (used once fastembed is installed).
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

# CORS origins for the Vite dev server.
FRONTEND_ORIGINS = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")

# Default Claude model when the user hasn't picked one yet.
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "claude-opus-4-8")
