"""Proactive-agent generation: Juno (code reviews) and Drake (architecture).

Guarded by persisted timestamps so restarting the server does not regenerate.
Due generations run in a background thread so the inbox endpoint stays snappy.
"""
from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone

from . import agent_state, inbox, knowledge, llm, personas, settings_store
from .routers.goals import fetch_goals

# Auto-generate at most one message per day per agent. The manual "New
# challenge / New snippet" button bypasses this for on-demand extras.
DRAKE_INTERVAL = timedelta(days=1)
JUNO_INTERVAL = timedelta(days=1)

_gen_lock = threading.Lock()
_generating: set[str] = set()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _due(last_iso: str | None, interval: timedelta) -> bool:
    if not last_iso:
        return True
    try:
        last = datetime.fromisoformat(last_iso)
    except ValueError:
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - last >= interval


def _learning_context() -> str:
    parts: list[str] = []
    goals = fetch_goals()
    if goals:
        parts.append("Focus areas: " + ", ".join(g["domain"] for g in goals))
    interests = knowledge.interest_names()
    if interests:
        parts.append("Interests: " + ", ".join(interests[:20]))
    focus = knowledge.current_focus()
    if focus:
        parts.append("Currently working on: " + focus["content"])
    return "\n".join(parts) or (
        "No focus areas recorded yet; use general software-engineering topics."
    )


def _as_text(item) -> str:
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        return str(item.get("question") or item.get("content") or item.get("text") or "").strip()
    return ""


def generate_drake() -> int:
    level = agent_state.get("drake_level") or 1
    prompt = (
        f"Pose ONE architectural question or design problem for the developer to work "
        f"through, at challenge level {level}/5 (1 = fundamentals, 5 = staff-level). "
        f"Ground it in the context below. Return ONLY a JSON array with a single string: "
        f"a self-contained question (2-5 sentences, may set up a short scenario). "
        f"No preamble.\n\nContext:\n{_learning_context()}"
    )
    text = llm.chat(
        [{"role": "user", "content": prompt}],
        model=settings_store.model_for("agents"),
        system_override=personas.DRAKE_PROMPT,
    )
    created = 0
    for item in llm._extract_json_array(text)[:1]:
        q = _as_text(item)
        if q:
            inbox.add_message("drake", q)
            created += 1
    if created:
        agent_state.set("drake_last", _now_iso())
    return created


def generate_juno() -> int:
    prompt = (
        "Write ONE short message from Juno (a junior dev) to their senior asking for a "
        "code review or help. Include a realistic short code snippet in a fenced code "
        "block that has a subtle bug, a rookie mistake, or reflects a small knowledge gap, "
        "plus a specific question about it. Under ~150 words. Pick the technology from the "
        "context. Output the message directly (markdown is fine), no preamble.\n\n"
        f"Context:\n{_learning_context()}"
    )
    text = llm.chat(
        [{"role": "user", "content": prompt}],
        model=settings_store.model_for("agents"),
        system_override=personas.JUNO_PROMPT,
    ).strip()
    if not text:
        return 0
    inbox.add_message("juno", text)
    agent_state.set("juno_last", _now_iso())
    return 1


_GENERATORS = {"drake": generate_drake, "juno": generate_juno}


def generate_now(agent: str) -> int:
    """Synchronous manual trigger (used by the 'ask for a new one' button)."""
    fn = _GENERATORS.get(agent)
    return fn() if fn else 0


def _run(agent: str, fn) -> None:
    try:
        fn()
    except Exception:  # best-effort; never crash the server on a bad generation
        pass
    finally:
        with _gen_lock:
            _generating.discard(agent)


def maybe_generate_async() -> None:
    """Kick off any due generations in the background. Guarded + non-blocking."""
    if not settings_store.load().get("api_key"):
        return  # no provider configured yet
    st = agent_state.load()
    plan = []
    if _due(st.get("drake_last"), DRAKE_INTERVAL):
        plan.append(("drake", generate_drake))
    if _due(st.get("juno_last"), JUNO_INTERVAL):
        plan.append(("juno", generate_juno))
    for agent, fn in plan:
        with _gen_lock:
            if agent in _generating:
                continue
            _generating.add(agent)
        threading.Thread(target=_run, args=(agent, fn), daemon=True).start()
