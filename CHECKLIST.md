# DevLockIn — Build Checklist

A fully-local, bring-your-own-model tool to take a single self-taught developer from
"AI-reliant and scattered" to elite in a chosen domain. Internal use only.

**Stack:** React (Vite) frontend · Python FastAPI backend · Postgres + pgvector (Docker) ·
BYO model provider (Claude today) · small local embedding model.

Legend: `[ ]` todo · `[~]` partial / scaffolded · `[x]` done.
Sections are ordered by priority — **Section 1 is what you use today**, Section 5 is lategame.

---

## Section 1 — Foundation (use it today)

The minimum that makes this a real, runnable tool you open in the browser.

- [x] Local dev scaffold: Vite + React frontend, FastAPI backend, one command to run each
- [x] Backend boots even with no DB / no embedding model (graceful degrade) so you're never blocked
- [x] **Settings → Model Provider**: paste your Claude API key + pick a model, stored locally
- [x] Per-role model selection (default / agents / search / summaries) — cheap Haiku for search
- [x] Job Queue + batching toggle (on by default): heavy/LLM jobs queued and run on demand
- [x] Chat assistant wired to your configured Claude model
- [x] Postgres container + **named backup volume** via `docker-compose`
- [x] `pgvector` extension enabled in DB init for embeddings
- [x] Goals UI: add/track the domains you want to become elite in
- [ ] Small **local embedding model** wired into the backend (lazy-loaded, optional dep)
- [ ] Consistency / streak tracker (did you show up today?)
- [ ] Health/status page: DB connected? model configured? embeddings available?
- [ ] One-command dev runner (`make dev` or a script that starts db + api + web)

## Section 2 — Core learning loop

Turn it from "a chat box" into a system that remembers you and drives daily practice.

- [x] Knowledge capture: agents log interests, jargon/insights, and current focus via tools
- [ ] Profile model: strengths, weak points, and progress tracked **from day one**
- [ ] Local document ingestion → RAG: PDFs, markdown, plain notes, text
- [ ] Knowledge base browser (see what's ingested, per domain)
- [ ] Retrieval-augmented chat (assistant cites your own uploaded sources)
- [ ] Daily task + goal generator (code-review agent hands you today's objective)
- [x] Flashcards: spaced repetition (SM-2), review history, stats, weaknesses/leech tracking
- [x] Quizzes: Professor `create_quiz` tool + take UI (score, per-answer feedback,
      attempt history/best score); wrong answers auto-become flashcards
- [x] Export chat → flashcards (Drake/Professor) / → quiz (Professor); Drake 💡 → interests
- [ ] Built-in LeetCode-style problem runner with AI feedback (basic tier)
- [x] **Drills**: zero-token timed practice (mcq / bug-spot / decision / written / MR review / lab),
      redo queue (wrong or >1.5× target until 2 clean runs), speed rounds, per-skill speed index, CSV export
- [x] Drill lab: local GitLab with seeded MRs, Moto AWS emulator, Redis + Celery playground (`node lab/lab.mjs up`)
- [x] Calendar (agenda view) for reminders, meetings, sync-ups, sessions
- [x] Agents can act on the calendar (tool use): Coach & Professor schedule/list events
- [ ] Reminders surface as notifications / due-soon badges

## Section 3 — Training agents & practice partners

The "cast of coaches" that makes practice adversarial and personal.

- [~] **Junior trainee** (Juno 🐣) whose code you review — sends snippets/questions to the
      chat inbox. TODO: escalating levels (intern → L1 → L2 → senior who *debates* you)
- [x] **Drake 🐉** (Principal): one architectural challenge a day to the inbox
      (persisted timestamp = restart-safe; "New challenge" for more), difficulty adapts
- [x] Chat inbox: proactive agent messages with per-channel + sidebar unread badges
- [x] **Professor** agent: recommends papers/notes and explains topics & sources you paste
- [ ] Professor pulls from the RAG knowledge base once ingestion lands (Section 2)
- [ ] Code-review agent that reviews **your** code and files findings
- [ ] Interview & role tracker: upcoming interviews, company culture, JD, requirements
- [ ] Web search for a company's past interview questions → per-interview training plan
- [ ] Junior bot that asks you probing questions on your weak topics
- [x] Interest tracker + "what you're working on" (Growth view over the knowledge log)
- [ ] Mood / motivation / behaviour trackers (lightweight daily check-ins)
- [ ] Progress dashboard tying trackers to goals

## Section 4 — Advanced ingestion & simulation

Broaden the inputs and add hands-on, break-things practice.

- [ ] Extended ingestion: YouTube links, draw.io XML, GitHub links/repos (incl. your own),
      MIT OCW, arXiv, Wikipedia
- [ ] DevOps lab + local Docker UI: create containers/solutions and simulate
- [ ] Break-fix modes: (1) "I broke X, how will you fix it correctly?" (2) "I broke something. Fix it."
- [ ] Client-ticket simulator bot (messages you tickets needing your expertise)
- [x] "Fellow nerd" bot (Davey 🤓): riffs/debates on news you share to his nerdslist
- [x] Per-technology news Feed (web-search scrape, links + preview, no summaries) with
      like/dislike to tune search preferences and "share to nerdslist"
- [ ] Scheduled/automatic feed refresh (currently on-demand via the Refresh button)

## Section 5 — Lategame / mastery & polish

Make it truly adaptive and aimed squarely at "among the best in the world."

- [ ] Deep personalization: the system continuously tailors itself to your nature
- [ ] Per-domain elite mastery pathways with measurable milestones
- [ ] Rich analytics: trend lines across mood, consistency, skill, interview-readiness
- [ ] Multi-agent orchestration (coach + junior + reviewer + ticket-bot working together)
- [ ] Model routing / cost controls across multiple providers
- [ ] Export / import of your whole profile + knowledge base (portable backups)
- [ ] Offline-capable local model fallback (run without any external API)

---

### What the current scaffold already gives you
- Browser UI with Dashboard, Chat, Goals, and Settings pages.
- Settings page to store your Claude API key + model locally (no DB required).
- Working chat against your configured Claude model.
- `docker-compose.yml` with Postgres + `pgvector` + a persistent backup volume.
- Goals stored in the DB when it's up (falls back to a local file when it isn't).

See `README.md` for how to run it.
