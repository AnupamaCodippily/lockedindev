"""Timed drills — a zero-token practice loop.

Everything here is deterministic: items come from JSON packs in `drills/data/`,
grading is local (auto for mcq/decision/bug, rubric self-check for the rest),
and progress is one JSON file in `backend/data/`. No model calls, no API spend.

The drilling rule: an item you get wrong, or right but slower than 1.5x its
target time, goes into the redo queue. It leaves only after two consecutive
clean runs (correct AND within target). Speed is part of "knowing it".
"""
from __future__ import annotations

import csv
import io
import json
import random
import statistics
from datetime import date, datetime
from pathlib import Path
from threading import Lock

from .config import BACKEND_DIR, DATA_DIR

PACKS_DIR = BACKEND_DIR.parent / "drills" / "data"
PROGRESS_PATH = DATA_DIR / "drills_progress.json"

AUTO_KINDS = {"mcq", "decision", "bug"}
SLOW_FACTOR = 1.5
CLEAN_STREAK_TO_CLEAR = 2
RUBRIC_PASS = 0.7

_lock = Lock()
_cache: dict = {"sig": None, "packs": [], "items": {}}


# ----------------------------------------------------------------- packs
def _sig() -> tuple:
    if not PACKS_DIR.exists():
        return ()
    return tuple(sorted((p.name, p.stat().st_mtime) for p in PACKS_DIR.glob("*.json")))


def _load() -> tuple[list[dict], dict[str, dict]]:
    sig = _sig()
    if sig != _cache["sig"]:
        packs, items = [], {}
        for p in sorted(PACKS_DIR.glob("*.json")):
            try:
                pack = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            packs.append({"day": pack.get("day"), "theme": pack.get("theme", p.stem),
                          "track": pack.get("track"),  # None = the main day-by-day plan
                          "ids": [i["id"] for i in pack.get("items", [])]})
            for it in pack.get("items", []):
                it.setdefault("day", pack.get("day"))
                items[it["id"]] = it
        packs.sort(key=lambda x: (x["day"] is None, x["day"] or 0))
        _cache.update(sig=sig, packs=packs, items=items)
    return _cache["packs"], _cache["items"]


HIDDEN = {"answer", "bug_lines", "explain", "model_answer"}


def public(item: dict) -> dict:
    """Item without answers — those come back only after an attempt."""
    return {k: v for k, v in item.items() if k not in HIDDEN}


def reveal(item: dict) -> dict:
    return {k: item[k] for k in HIDDEN if k in item}


def answer_key(item_id: str) -> dict | None:
    """Key for self-checked kinds, needed *before* you tick the rubric.
    Auto-graded kinds never get an early key."""
    item = _load()[1].get(item_id)
    if not item or item["kind"] in AUTO_KINDS:
        return None
    return reveal(item)


# -------------------------------------------------------------- progress
def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _pload() -> dict:
    if PROGRESS_PATH.exists():
        try:
            return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"started_on": date.today().isoformat(), "attempts": [], "state": {}}


def _psave(p: dict) -> None:
    tmp = PROGRESS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, indent=1), encoding="utf-8")
    tmp.replace(PROGRESS_PATH)


def today_day() -> int:
    """Day N of the plan, counted from the first time you opened Drills, but never
    more than one past the last day you worked on, so a break doesn't skip days."""
    p = _pload()
    packs, _ = _load()
    main = {k["day"] for k in packs if not k["track"]}  # tracks are self-paced, outside the plan
    today = date.today().isoformat()
    started = date.fromisoformat(p["started_on"])
    reached = max((a.get("day") or 0 for a in p["attempts"]
                   if a.get("mode") == "day" and a.get("day") in main and a["at"][:10] < today), default=0)
    max_day = max([d or 0 for d in main] or [1])
    return max(1, min(max_day, reached + 1, (date.today() - started).days + 1))


def skills() -> list[str]:
    return sorted({i["skill"] for i in _load()[1].values()})


# --------------------------------------------------------------- grading
def grade(item: dict, response: dict, elapsed: float) -> dict:
    kind = item["kind"]
    target = float(item.get("target_sec") or 60)
    detail: dict = {}
    if kind in ("mcq", "decision"):
        choice = response.get("choice")
        correct = choice == item["answer"]
        score = 1.0 if correct else 0.0
    elif kind == "bug":
        picked = {int(x) for x in response.get("lines", [])}
        groups = [set(g) for g in item["bug_lines"]]
        found = sum(1 for g in groups if g & picked)
        all_bug_lines = set().union(*groups) if groups else set()
        false_pos = len(picked - all_bug_lines)
        score = max(0.0, found / len(groups) - 0.25 * false_pos)
        correct = found == len(groups) and false_pos <= 1
        detail = {"found": found, "total": len(groups), "false_positives": false_pos}
    else:  # short / config / review / lab: self-check against the rubric
        rubric = item.get("rubric") or []
        checked = {int(x) for x in response.get("checked", []) if 0 <= int(x) < len(rubric)}
        score = len(checked) / len(rubric) if rubric else 0.0
        correct = score >= RUBRIC_PASS
        detail = {"checked": len(checked), "total": len(rubric)}
    ratio = elapsed / target if target else 1.0
    slow = ratio > SLOW_FACTOR
    clean = correct and ratio <= 1.0
    speed_mult = min(1.5, 1.0 / ratio) if ratio > 0 else 1.5
    points = round(100 * score * speed_mult) if correct else round(30 * score)
    return {"correct": correct, "score": round(score, 3), "ratio": round(ratio, 2),
            "slow": slow, "clean": clean, "points": points, **detail}


def record_attempt(item_id: str, response: dict, elapsed: float, mode: str = "day") -> dict | None:
    _, items = _load()
    item = items.get(item_id)
    if not item:
        return None
    elapsed = max(0.5, float(elapsed))
    g = grade(item, response, elapsed)
    with _lock:
        p = _pload()
        st = p["state"].setdefault(item_id, {"seen": 0, "passes": 0, "fails": 0,
                                             "clean_streak": 0, "redo": False, "best_ratio": None})
        st["seen"] += 1
        st["last_at"] = _now()
        if g["correct"]:
            st["passes"] += 1
        else:
            st["fails"] += 1
        if g["clean"]:
            st["clean_streak"] += 1
            if st["redo"] and st["clean_streak"] >= CLEAN_STREAK_TO_CLEAR:
                st["redo"] = False
        else:
            st["clean_streak"] = 0
            if not g["correct"] or g["slow"]:
                st["redo"] = True
        if g["correct"]:
            st["best_ratio"] = g["ratio"] if st["best_ratio"] is None else min(st["best_ratio"], g["ratio"])
        p["attempts"].append({
            "item": item_id, "at": _now(), "day": item.get("day"), "skill": item["skill"],
            "kind": item["kind"], "mode": mode, "elapsed": round(elapsed, 1),
            "target": item.get("target_sec"), **{k: g[k] for k in ("correct", "score", "ratio", "points")},
        })
        _psave(p)
    if g["clean"]:
        verdict = "Clean — right and on time."
    elif g["correct"] and g["slow"]:
        verdict = "Right, but too slow. Back in the redo queue."
    elif g["correct"]:
        verdict = "Right, a bit over target."
    else:
        verdict = "Missed. Added to the redo queue."
    return {**g, "verdict": verdict, "reveal": reveal(item), "state": st}


# -------------------------------------------------------------- sessions
def session(mode: str = "day", day: int | None = None, n: int = 12,
            skill: str | None = None, seed: int | None = None) -> list[dict]:
    packs, items = _load()
    state = _pload()["state"]
    rng = random.Random(seed)
    redo = sorted((i for i, s in state.items() if s.get("redo") and i in items),
                  key=lambda i: state[i].get("last_at", ""))

    if mode == "redo":
        ids = redo
    elif mode == "speed":
        pool = [i for i in items.values() if i["kind"] in AUTO_KINDS
                and (not skill or i["skill"] == skill)
                and (day is None or (i.get("day") or 0) <= day)]

        def weight(it: dict) -> float:  # weak + slow + unseen items come up more
            s = state.get(it["id"])
            if not s:
                return 2.0
            w = 1.0 + 2.0 * s.get("fails", 0) / max(1, s.get("seen", 1))
            if s.get("redo"):
                w += 2.0
            return w + max(0.0, (s.get("best_ratio") or 1.0) - 1.0)

        picked: list[str] = []
        pool = list(pool)
        while pool and len(picked) < n:
            it = rng.choices(pool, weights=[weight(x) for x in pool])[0]
            picked.append(it["id"])
            pool.remove(it)
        ids = picked
    else:  # day plan: warm up with up to 6 redo items from earlier days, then the day
        day = day or today_day()
        pack = next((p for p in packs if p["day"] == day), None)
        day_ids = pack["ids"] if pack else []
        warm = [i for i in redo if items[i].get("day") != day][:6]
        ids = warm + day_ids
    return [public(items[i]) for i in ids if i in items]


# ----------------------------------------------------------------- stats
def stats() -> dict:
    packs, items = _load()
    p = _pload()
    attempts = p["attempts"]
    state = p["state"]

    by_skill: dict[str, dict] = {}
    for a in attempts:
        s = by_skill.setdefault(a["skill"], {"attempts": 0, "correct": 0, "ratios": []})
        s["attempts"] += 1
        s["correct"] += 1 if a["correct"] else 0
        if a["correct"]:
            s["ratios"].append(a["ratio"])
    skills = []
    for name, s in sorted(by_skill.items()):
        skills.append({
            "skill": name, "attempts": s["attempts"],
            "accuracy": round(s["correct"] / s["attempts"], 2) if s["attempts"] else 0,
            # median time/target on correct answers: < 1.0 means faster than target
            "speed_index": round(statistics.median(s["ratios"]), 2) if s["ratios"] else None,
            "redo": sum(1 for i, st in state.items() if st.get("redo") and items.get(i, {}).get("skill") == name),
        })

    days = []
    for pk in packs:
        ids = pk["ids"]
        done = sum(1 for i in ids if state.get(i, {}).get("seen"))
        clean = sum(1 for i in ids if state.get(i, {}).get("clean_streak", 0) > 0)
        days.append({"day": pk["day"], "theme": pk["theme"], "track": pk["track"], "total": len(ids), "done": done, "clean": clean})

    per_day: dict[str, dict] = {}
    for a in attempts:
        d = a["at"][:10]
        x = per_day.setdefault(d, {"date": d, "attempts": 0, "points": 0, "correct": 0})
        x["attempts"] += 1
        x["points"] += a["points"]
        x["correct"] += 1 if a["correct"] else 0
    history = sorted(per_day.values(), key=lambda x: x["date"])

    streak, cur = 0, date.today()
    dates = {h["date"] for h in history}
    while cur.isoformat() in dates:
        streak += 1
        cur = date.fromordinal(cur.toordinal() - 1)

    slowest = sorted(
        ({"id": i, "title": items[i]["title"], "skill": items[i]["skill"], "best_ratio": st["best_ratio"]}
         for i, st in state.items() if i in items and st.get("best_ratio")),
        key=lambda x: -x["best_ratio"])[:8]

    return {"today_day": today_day(), "started_on": p["started_on"], "total_items": len(items),
            "attempts": len(attempts), "points": sum(a["points"] for a in attempts),
            "redo_count": sum(1 for i, s in state.items() if s.get("redo") and i in items),
            "streak_days": streak, "skills": skills, "days": days, "history": history,
            "slowest": slowest}


def export_csv() -> str:
    buf = io.StringIO()
    cols = ["at", "item", "day", "skill", "kind", "mode", "elapsed", "target", "ratio", "correct", "score", "points"]
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for a in _pload()["attempts"]:
        w.writerow(a)
    return buf.getvalue()


def reset(keep_start: bool = False) -> None:
    with _lock:
        p = _pload()
        fresh = {"started_on": p["started_on"] if keep_start else date.today().isoformat(),
                 "attempts": [], "state": {}}
        _psave(fresh)
