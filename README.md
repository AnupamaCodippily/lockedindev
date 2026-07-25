# DevLockIn

A fully-local, bring-your-own-model tool to take a single self-taught developer from
"AI-reliant and scattered" to **elite** in a chosen domain. Internal use only.

- **Frontend:** React + Vite (fast startup, snappy) — you open each feature in the browser.
- **Backend:** Python FastAPI — one process, local.
- **DB:** Postgres + `pgvector` in Docker, with a persistent backup volume.
- **Model:** Bring your own. Ships wired to Claude; paste your key in Settings.
- **Embeddings:** small local model (optional, lazy-loaded).

The roadmap and priorities live in [`CHECKLIST.md`](./CHECKLIST.md).

---

## Run it today

You can use **Settings + Chat + Goals** immediately — Docker and embeddings are optional
and the backend degrades gracefully without them.

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # see note on Python version below
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend runs at http://localhost:8000 (`/docs` for the API, `/api/health` for status).

### 2. Frontend (Vite)

```bash
cd frontend
npm install        # or: bun install
npm run dev        # or: bun run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api` to the backend.

### 3. First-run setup in the browser

1. **Settings** → paste your Claude API key, pick a model, Save.
2. **Chat** → talk to your coach.
3. **Goals** → add the domains you want to master.

---

## Database (Postgres + pgvector)

Optional today, required for RAG/knowledge-base features later.

```bash
docker compose up -d          # starts Postgres 16 + pgvector
./infra/backup.sh             # dump the DB into the persistent backup volume
```

- Data volume: `devlockin_pgdata` · Backup volume: `devlockin_pgbackup`
- Init SQL (extension + tables) lives in `infra/initdb/`.

> **Docker in WSL:** if `docker` isn't found, enable *Docker Desktop → Settings → Resources
> → WSL integration* for this distro, then re-run. Until then, the backend uses a local-file
> fallback for Goals so you're never blocked.

---

## Notes on this environment

- **Python 3.14 is very new.** Some wheels (`psycopg[binary]`, embedding libs) may not exist
  for it yet. If `pip install` fails on those, create the backend venv with **Python 3.11 or
  3.12**. The core API (FastAPI + Anthropic SDK) works regardless; DB/embedding features light
  up once their drivers install.
- **Embeddings** are off until you install `fastembed` (uncomment it in
  `backend/requirements.txt`). Everything else runs without it. Model defaults to
  `BAAI/bge-small-en-v1.5` (384-dim, matches the `chunks.embedding` column).
- **bun or node:** the frontend works with either. `bun install && bun run dev` or the npm
  equivalents.

## Layout

```
backend/   FastAPI app (settings, chat, goals, health) — boots with no DB
frontend/  Vite + React (Dashboard, Chat, Goals, Settings)
infra/     docker init SQL + backup script
docker-compose.yml   Postgres + pgvector + backup volume
CHECKLIST.md         prioritized build plan (5 sections)
```
