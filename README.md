# DevLockIn

A fully-local, bring-your-own-model tool to take a single self-taught developer from
"AI-reliant and scattered" to **elite** in a chosen domain. You run it on your own machine
and open each feature in the browser.

**What's inside**

- **Drills ⏱ (zero tokens)** — a timed practice loop for senior/staff work: spot bugs, make
  calls, write configs from memory, review real merge requests in a local GitLab, and run
  AWS labs against a local emulator. Wrong or slow answers come back until they're right
  *and* fast. Ships with a 10-day plan plus a Linux systems track (351 items). See [`drills/`](./drills/README.md) and
  [`lab/`](./lab/README.md). No API key needed.
- **Chat with a cast of agents** — Coach (blunt mentor), Professor (papers/explainer),
  Davey 🤓 (nerdy friend), Juno 🐣 (junior whose code you review), Drake 🐉 (principal who
  sends daily architecture challenges).
- **Goals, Calendar, Growth** — track domains, reminders/sync-ups (agents can schedule),
  and what the agents have learned about you.
- **Feed** — per-technology news scraped via web search (links + preview, no summaries),
  with like/dislike tuning and "share to nerdslist".
- **Flashcards** (spaced repetition + stats/weaknesses) and **Quizzes** (Professor sets
  tests; wrong answers become flashcards).
- **Job Queue** — heavy/LLM work (exports, summaries) is batched so you control spend.

- **Frontend:** React + Vite. **Backend:** Python + FastAPI. **DB:** Postgres + `pgvector`
  in Docker (optional — the app falls back to local files without it).

Roadmap and priorities: [`CHECKLIST.md`](./CHECKLIST.md).

---

## ⚠️ Read this first — cost & responsibility

**This tool spends money on your Anthropic API key.** Chatting with agents, refreshing the
Feed (web search), the daily Juno/Drake generation, and every export/summary job all make
**paid API calls**. Some of them (web search, tool loops, long conversations) can burn a
**lot** of tokens quickly.

Protect yourself:

- **Set a hard spending limit** in the [Anthropic Console](https://console.anthropic.com/)
  (Billing → usage limits) before you start.
- **Keep batching ON** (it is by default) so exports/summaries queue instead of firing
  automatically — you run them deliberately from the **Jobs** page.
- **Use cheap models for high-volume roles.** In **Settings → Models by role**, the
  `search` and `summaries` roles default to Haiku; leave them cheap.
- **Watch the Feed.** "Refresh all" runs a web search per technology — do it intentionally.

> **No warranty, no liability.** This is a personal project shared as-is under the MIT
> license (see [`LICENSE`](./LICENSE)). The author is **not responsible** for how you use
> it, for any API charges you incur, or for any consequences of those charges — including
> a large or unexpected bill. **Your API usage and its costs are entirely your own.**
> If that's not acceptable to you, don't run it.

---

## Prerequisites

| Need | Version | Notes |
|---|---|---|
| **Node.js + npm** | Node 20.19+ or 22.12+ | For the frontend. `npm` ships with Node. |
| **Python** | **3.11 or 3.12 recommended** | 3.10+ works. On very new Python (3.13/3.14) some wheels (`psycopg`, embeddings) may not exist yet — prefer 3.11/3.12. |
| **Anthropic API key** | — | Create one at [console.anthropic.com](https://console.anthropic.com/) → API keys. **Anthropic/Claude is currently the only supported provider** (bring-your-own-model is designed in, but no other provider is wired up yet). |
| **Docker Desktop** | any recent | **Optional.** Only needed for the Postgres database. Without it, data lives in local JSON files under `backend/data/`. |

---

## Setup

Clone the repo, then set up the two halves. Backend and frontend run as **two processes**
(two terminals).

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Create your local settings from the example (your model choices + API key live here).
mkdir -p data && cp settings.example.json data/settings.json

uvicorn app.main:app --reload --port 8000
```

`settings.example.json` is the committed template; the copy at **`backend/data/settings.json`**
is yours and is **git-ignored** (it holds your API key, so it never gets committed). You can
paste your key straight into that file, or leave `api_key` empty and set it in the **Settings**
page later. The app also creates a default `data/settings.json` on first save if you skip this
copy — so it's optional, but it gives you a file to edit directly and documents every option.

Backend serves at **http://localhost:8000** (`/docs` = API explorer, `/api/health` = status).
It boots even with no database and no embedding model — those features simply stay off until
their dependencies/containers are available.

### 2. Frontend (Vite + React)

Use **`npm ci`** for a clean, reproducible install from the committed `package-lock.json`
(don't use `npm install` unless you intend to change dependencies):

```bash
cd frontend
npm ci
npm run dev
```

(If `npm ci` ever complains that the lockfile is out of sync — e.g. after someone bumps a
dependency — run `npm install` once to regenerate `package-lock.json`, then `npm run dev`.)

Open **http://localhost:5173**. The dev server proxies `/api` to the backend on port 8000,
so both must be running.

### 3. Database (optional — Postgres + pgvector)

The app works without this (local-file fallback). Enable it for persistent, backup-able
storage:

```bash
docker compose up -d          # Postgres 16 + pgvector
./infra/backup.sh             # dump the DB into the persistent backup volume
```

- Data volume: `devlockin_pgdata` · Backup volume: `devlockin_pgbackup`
- Schema (extensions + tables) is created automatically on first start from `infra/initdb/`,
  and the backend also self-heals missing tables on boot.

### 4. First run (in the browser)

1. **Settings** → paste your **Anthropic API key**, pick your per-role models, Save.
   (This writes to `backend/data/settings.json` — the git-ignored copy you made from
   `settings.example.json`. Your key never leaves your machine and is never committed.)
2. **Chat** → talk to the Coach.
3. **Goals** → add the domains you want to master. The agents build on these.

---

## Troubleshooting

- **`pip install` fails on `psycopg` / embeddings:** you're likely on Python 3.13/3.14 with
  no prebuilt wheels. Recreate the venv with **Python 3.11 or 3.12**. The core app (FastAPI +
  Anthropic SDK) works either way.
- **Embeddings show "unavailable":** that's expected — they're optional. Install `fastembed`
  (uncomment it in `backend/requirements.txt`) to enable local embeddings
  (`BAAI/bge-small-en-v1.5`, 384-dim).
- **`docker` not found in WSL:** enable *Docker Desktop → Settings → Resources → WSL
  integration* for your distro. Until then the app uses its local-file fallback.
- **"No API key configured":** set it in **Settings** — nothing that calls the model works
  without it.
- **Frontend can't reach the API:** make sure the backend is running on port 8000 (the Vite
  proxy points there).

---

## Project layout

```
backend/          FastAPI app
  app/            routers/ (chat, feed, flashcards, quizzes, jobs, calendar, ...)
                  + stores (knowledge, inbox, flashcards, quizzes, jobs, ...)
  data/           local-file fallback + your settings/API key (git-ignored)
frontend/         React + Vite (Dashboard, Chat, Goals, Calendar, Feed, Growth,
                  Flashcards, Quizzes, Jobs, Settings)
infra/            docker init SQL + backup script
docker-compose.yml   Postgres + pgvector + backup volume
CHECKLIST.md      prioritized roadmap (5 sections)
LICENSE           MIT
```

---

## License

MIT — see [`LICENSE`](./LICENSE). Provided **as-is, without warranty of any kind**. Using it,
and any costs it incurs (see the cost warning above), are your own responsibility.
