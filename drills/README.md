# Drills — timed, zero-token practice

The **Drills** page is the part of DevLockIn you can use every day without spending a
cent on API calls. No model is involved: items are JSON, grading is local, progress is a
JSON file in `backend/data/drills_progress.json` (export to CSV from the Stats tab).

## The loop

- **Day plan (1–5).** Each day has a theme and ~25 items (~40–60 min at target pace).
  Day N opens with up to 6 of your redo items from earlier days as a warm-up.
- **Every item is timed** against a target. The timer goes amber at 1× and red at 1.5×.
- **Redo queue.** Wrong, *or* right but slower than 1.5× target → redo. An item leaves the
  queue only after **two clean runs in a row** (right and within target).
- **Speed round.** Auto-graded items only, weighted toward misses, slow items and unseen ones.
  Filter by skill. This is the "how fast can I spot it" drill.
- **Stats.** Accuracy and *speed index* (median time ÷ target on correct answers) per skill,
  slowest items, daily log, streak.

## Item kinds

| kind | how it's graded | what it trains |
|---|---|---|
| `mcq` | auto, one click / key `1–9` | recall speed |
| `decision` | auto (choice) + a rubric of what a strong answer covers | making the call |
| `bug` | auto — click every buggy line; all bugs found and ≤1 false positive to pass | reading code fast |
| `short` | write it, reveal the model answer, tick the rubric honestly (≥70% passes) | explaining under time |
| `config` | same, for Dockerfiles / YAML / config from memory | writing it cold |
| `review` | do a real MR review in local GitLab, then tick the issues you caught | staff-level review |
| `lab` | hands-on in the lab (AWS emulator, Celery, git), self-verified | doing it, not reading it |

The 5-day set: **131 items** — Docker, Git, Python, Java, Spring, Celery, AWS, OpenSearch,
systems/contention, plus 5 GitLab MR reviews and 6 hands-on labs.

| Day | Theme |
|---|---|
| 1 | Containers, Git and the review loop |
| 2 | Java & Spring under load |
| 3 | Python & Celery: async work that doesn't double-charge |
| 4 | AWS building blocks + OpenSearch |
| 5 | Staff gauntlet: contention, incidents, decisions |

## Adding your own items

`drills/data/*.json` is what the app serves — any `*.json` file there with
`{ "day": N, "theme": "...", "items": [...] }` is picked up on the next request.

Writing code-heavy items in JSON is painful, so the set is authored in Python:

```bash
cd drills/authoring
# edit day1.py … day5.py (or add day6.py and extend the range in build.py)
python build.py ../data           # validates ids, answers, bug line numbers
python build.py ../data --show    # prints every bug snippet with its marked lines
python reviews.py ../../lab/reviews   # regenerates the MR review repos
```

(No Python on a machine? Edit the JSON directly — the shapes are in `authoring/common.py`.)
