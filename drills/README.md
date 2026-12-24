# Drills — timed, zero-token practice

The **Drills** page is the part of DevLockIn you can use every day without spending a
cent on API calls. No model is involved: items are JSON, grading is local, progress is a
JSON file in `backend/data/drills_progress.json` (export to CSV from the Stats tab).

## The loop

- **Day plan (1–10).** Each day has a theme and 25–31 items (~40–65 min at target pace).
  Miss a few days and the plan waits: it never moves more than one day past your last one.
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

**351 items** in all: a 10-day plan (274) and a self-paced Linux systems track (77). They cover Docker, Git,
Python, Java, Spring, Celery, AWS, OpenSearch, databases, distributed systems and Linux internals.

| Day | Theme |
|---|---|
| 1 | Containers, Git and the review loop |
| 2 | Java & Spring under load |
| 3 | Python & Celery: async work that doesn't double-charge |
| 4 | AWS building blocks + OpenSearch |
| 5 | Staff gauntlet: contention, incidents, decisions |
| 6 | Git recovery, CI/CD and container ops |
| 7 | Java concurrency and Spring in anger |
| 8 | Python in production and Celery at scale |
| 9 | AWS networking, events and OpenSearch queries |
| 10 | Staff gauntlet II: databases, distributed systems, leadership |

### Linux systems track

What a container really is, and why the kernel kills things. Separate from the day plan: start it any time.

| Part | Pack | Theme |
|---|---|---|
| 1 | `day11` | Processes, signals and PID 1 |
| 2 | `day12` | Namespaces, cgroups and the OOM killer |
| 3 | `day13` | OverlayFS, container networking and debugging |

The labs need Linux with cgroup v2 and systemd, but no root and no Docker: Ubuntu on WSL2 works. Work in
your Linux home folder, not under `/mnt/c`. All code is Python and bash.

Read alongside it:

- *Containers From Scratch*, a talk by Liz Rice. Watch it before the part 2 container lab.
- `man 7 signal`, `man 7 pid_namespaces`, `man 7 cgroups`, `man 7 namespaces`: the specification itself.
- Brendan Gregg's site and his book *Systems Performance*, for scheduling, memory, page cache and IO.
- Julia Evans' zines (*How Containers Work!*, *Linux debugging tools you'll love*). Some are paid.
- *The TTY demystified* by Linus Åkesson, for process groups, sessions and Ctrl-C.

Already running the lab? `node lab/lab.mjs seed` adds new MRs and leaves existing ones alone.

## Adding your own items

`drills/data/*.json` is what the app serves — any `*.json` file there with
`{ "day": N, "theme": "...", "items": [...] }` is picked up on the next request.

Writing code-heavy items in JSON is painful, so the set is authored in Python:

```bash
cd drills/authoring
# edit day1.py … day13.py, or add day14.py (picked up automatically).
# Set TRACK = "..." in a file to keep it out of the day plan.
python reviews.py ../../lab/reviews   # regenerates the MR review repos (run before build.py)
python build.py ../data           # validates ids, answers, bug lines, MR slugs
python build.py ../data --show    # prints every bug snippet with its marked lines
```

In `bug(...)`, mark a buggy line by number or by a snippet found on that line only. The build also
reports how often the right answer is the longest option; keep that low, or people can guess.

(No Python on a machine? Edit the JSON directly — the shapes are in `authoring/common.py`.)
