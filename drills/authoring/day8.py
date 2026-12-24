from common import *

DAY = 8
THEME = "Python in production and Celery at scale"

ITEMS = [
mcq("d8-01", "python", "Unbound local",
    "What happens when `bump()` is called?",
    ["It prints 0, then 1", "UnboundLocalError", "It prints 0 and the global stays 0", "NameError on `total += 1`"],
    1, "Assigning to `total` anywhere in the function makes it local for the whole body, so the print reads it before assignment. Use `global`, or better, pass and return the value.", t=20, d=1,
    code="""
    total = 0

    def bump():
        print(total)
        total += 1
    """, lang="python"),

mcq("d8-02", "python", "List multiplication",
    "After `grid = [[0] * 3] * 3; grid[0][0] = 1`, what is `grid[2][0]`?",
    ["0", "1", "None", "IndexError"],
    1, "The outer `* 3` copies a reference to the same inner list three times. Use `[[0] * 3 for _ in range(3)]`.", t=12, d=1),

mcq("d8-03", "python", "gather and failures",
    "`await asyncio.gather(a(), b(), c())` (default args) and `b` raises. What happens to `a` and `c`?",
    ["Both are cancelled immediately", "They keep running, but their results are lost to the caller",
     "gather waits for both, then raises", "Their results are returned with None for b"],
    1, "The first exception propagates and the siblings carry on unattended. `asyncio.TaskGroup` (3.11+) cancels siblings and waits; `return_exceptions=True` collects everything.", t=25, d=2),

mcq("d8-04", "python", "Vanishing background task",
    "A task created by `asyncio.create_task(send())` sometimes never finishes, with no error. Most likely reason?",
    ["create_task only schedules on the next loop start", "Nothing holds a reference to it, so it may be garbage collected",
     "Tasks are limited to one per event loop iteration", "Exceptions in tasks stop the event loop"],
    1, "The event loop keeps only weak references to tasks. Store the task in a set and discard it in a done callback, or use a TaskGroup.", t=25, d=3),

mcq("d8-05", "python", "requests timeout",
    "What is the default timeout of `requests.get(url)`?",
    ["30 seconds", "None: it can wait forever", "60 seconds to connect, 60 to read", "Whatever `socket` picks, normally 5 seconds"],
    1, "Always pass `timeout=(connect, read)`. Note the read timeout is per socket read, not a total deadline.", t=10, d=1),

mcq("d8-06", "python", "Threads or processes",
    "You need to hash 10,000 large files' already-loaded contents with a pure-Python algorithm on 8 cores, using a standard (GIL) CPython build. Best tool?",
    ["ThreadPoolExecutor", "ProcessPoolExecutor", "asyncio.gather", "A single thread with a bigger buffer"],
    1, "Pure-Python CPU work holds the GIL, so threads don't run it in parallel. (hashlib's C code releases the GIL for large inputs, so there threads would work.) Watch the pickling cost of large arguments.", t=20, d=2),

mcq("d8-07", "python", "Naive datetimes",
    "What is wrong with `datetime.utcnow()` for storing timestamps?",
    ["It returns local time on Windows", "It returns a value with no timezone attached",
     "It has only one-second resolution", "It drifts after daylight saving changes"],
    1, "Later code (such as `.timestamp()`) treats the naive value as local time. Use `datetime.now(timezone.utc)`. `utcnow` is deprecated since 3.12.", t=15, d=1),

mcq("d8-08", "python", "except Exception and cancellation",
    "In Python 3.8+, does `except Exception:` around an `await` swallow task cancellation?",
    ["Yes, always", "No: CancelledError derives from BaseException", "Only when the task has a timeout", "Yes, unless you call `task.uncancel()`"],
    1, "It moved to BaseException in 3.8. A bare `except:` still swallows it, which stops shutdown and timeouts from working. If you catch CancelledError to clean up, re-raise it.", t=20, d=2),

mcq("d8-09", "python", "FastAPI def vs async def",
    "A FastAPI endpoint calls a blocking DB driver. Which signature is safer?",
    ["`async def`, since FastAPI awaits it", "Plain `def`, which runs in a thread pool",
     "Either, as Starlette detects blocking calls", "`async def` with `await asyncio.sleep(0)` first"],
    1, "Plain `def` endpoints run in a worker thread pool, so they don't block the event loop. The pool is limited (40 threads by default), so it's still a capacity ceiling.", t=20, d=2),

mcq("d8-10", "celery", "Publishing inside a transaction",
    "`task.delay(order.id)` is called inside `transaction.atomic()`. The worker sometimes raises DoesNotExist. Best fix?",
    ["Add countdown=5 to the call", "Publish with transaction.on_commit", "Pass the whole order object instead", "Set task_acks_late to True"],
    1, "The worker can start before the row is committed. A countdown only makes the race rarer. `on_commit` also avoids enqueuing work for a rolled-back order.", t=20, d=2),

mcq("d8-11", "celery", "Pool for IO tasks",
    "Tasks spend 95% of their time waiting on HTTP. Which worker setup gets the most throughput per GB of RAM?",
    ["prefork with concurrency 100", "gevent with concurrency 200", "solo, with one container per task", "prefork with autoscale 4 to 16"],
    1, "Greenlets are cheap while waiting; each prefork child is a full process. Check that your libraries cooperate with monkey-patching, and note that soft time limits aren't supported under gevent.", t=25, d=2),

mcq("d8-12", "celery", "Worker lost",
    "A prefork child is OOM-killed mid-task. The task has `acks_late=True` and nothing else set. What happens to the message?",
    ["It is redelivered to another worker", "It is acked and the task is marked failed",
     "It stays unacked until the broker restarts", "It moves to the dead-letter queue"],
    1, "By default Celery acks when a child dies, to avoid a poison task killing workers forever. Set `task_reject_on_worker_lost=True` to requeue, and only with a delivery cap or DLQ.", t=30, d=3),

mcq("d8-13", "celery", "Stale work",
    "A 3-hour outage leaves thousands of 'refresh dashboard' tasks queued, one per minute per user. How do you stop them all running on recovery?",
    ["Lower the worker's prefetch multiplier", "Set `expires` when publishing", "Set a shorter visibility timeout", "Raise the worker concurrency to clear them faster"],
    1, "Expired tasks are discarded when a worker receives them. Set it a little under the schedule interval for periodic work whose value fades.", t=20, d=2),

mcq("d8-14", "celery", "rate_limit scope",
    "A vendor allows 100 calls/min. You set `rate_limit='100/m'` on the task and run 5 workers. What rate can you reach?",
    ["100/min", "500/min", "20/min", "100/min per queue"],
    1, "The limit applies per worker instance, not globally. Use a dedicated queue with one worker, divide the limit, or use a shared token bucket in Redis.", t=20, d=2),

mcq("d8-15", "celery", "Priority work",
    "Password-reset emails wait behind 200k report tasks. Most robust fix?",
    ["Set priority=9 on the email task", "Route emails to their own queue and workers", "Raise concurrency on the existing workers", "Split the reports into smaller tasks"],
    1, "Dedicated workers guarantee capacity whatever the reports do. Broker priorities depend on the broker, and prefetched messages ignore them.", t=20, d=1),

bug("d8-16", "python", "HTTP fetcher",
    "Click the lines that will hurt in production.",
    """
    import requests

    _cache = {}

    def fetch_profile(user_id):
        if user_id in _cache:
            return _cache[user_id]
        for attempt in range(5):
            try:
                r = requests.get(f"https://api.example.com/u/{user_id}", verify=False)
                data = r.json()
                _cache[user_id] = data
                return data
            except:
                pass
        return {}
    """, "python", ["_cache = {}", "requests.get(", ["data = r.json()", "_cache[user_id] = data"], ["except:", "pass"], "return {}"],
    """The module-level dict never evicts or expires. The request has no timeout and disables TLS checks. Status isn't checked, so a JSON error body gets cached as a profile forever: call `raise_for_status()`. The bare `except: pass` hides every failure and retries with no backoff. Returning `{}` makes 'API down' look like 'empty profile'.""", t=75, d=2),

bug("d8-17", "python", "SQL and files",
    "Click every line with a security or correctness problem.",
    """
    import os, pickle, sqlite3, subprocess

    def export(db, user, fmt, upload):
        prefs = pickle.loads(upload.read())
        cur = db.execute(f"SELECT * FROM orders WHERE user = '{user}'")
        path = os.path.join("/srv/exports", prefs["filename"])
        f = open(path, "w")
        for row in cur:
            f.write(",".join(map(str, row)) + "\\n")
        subprocess.run(f"convert {path} --to {fmt}", shell=True)
        return path
    """, "python", ["pickle.loads", "SELECT * FROM orders", "os.path.join", ['f = open(path', 'f.write('], "shell=True"],
    """Unpickling an upload is remote code execution: use JSON. The f-string query is SQL injection. `filename` can be `../../etc/cron.d/x` or an absolute path, which `join` honours. The file is never closed, so the converter may read an unflushed, truncated file: use `with`. `shell=True` with user input is command injection: pass a list.""", t=75, d=2),

bug("d8-18", "python", "Async worker",
    "This service freezes under load and leaks connections. Click the lines responsible.",
    """
    import asyncio, aiohttp, time

    async def fetch(url):
        session = aiohttp.ClientSession()
        async with session.get(url) as r:
            return await r.json()

    async def main(urls):
        results = await asyncio.gather(*[fetch(u) for u in urls])
        for r in results:
            save(r)
            time.sleep(0.05)
        return len(results)
    """, "python", ["session = aiohttp.ClientSession()", "asyncio.gather", "time.sleep(0.05)"],
    """A session per request that's never closed leaks sockets and defeats connection reuse: share one with `async with`. `gather` over every URL launches them all at once: bound it with a semaphore. `time.sleep` blocks the whole event loop: use `await asyncio.sleep`. (If `save` does blocking IO, it has the same problem.)""", t=60, d=2),

bug("d8-19", "celery", "Import pipeline",
    "Click the lines that cause duplicates, stuck chords or broker trouble.",
    """
    @app.task(bind=True, acks_late=True)
    def import_file(self, path):
        rows = open(path).read()
        chord(
            (import_row.s(r) for r in rows.splitlines()),
            finish.s(path),
        ).get()

    @app.task(ignore_result=True)
    def import_row(row):
        Customer.objects.create(**parse(row))

    @app.task
    def finish(results, path):
        os.remove(path)
    """, "python", ["rows = open(path).read()", ").get()", "ignore_result=True", "Customer.objects.create"],
    """The path is local to one machine, and the whole file is read into memory: pass an object-storage key and stream it. `.get()` inside a task blocks a slot and can deadlock the pool (Celery raises RuntimeError by default). Chord header tasks must store results, so `ignore_result=True` breaks the chord. `create` with acks_late duplicates rows on redelivery: upsert on a natural key. One message per row is also chatty, so chunk it.""", t=90, d=3),

bug("d8-20", "python", "Tests that prove nothing",
    "Click the lines that make these tests worthless or flaky.",
    """
    @patch("shop.orders.calculate_total", return_value=90)
    def test_discount(mock_total):
        assert calculate_total([Item(100)], code="TEN") is not None

    def test_expiry():
        c = Coupon(expires=datetime(2030, 1, 1))
        assert c.is_valid()

    def test_rejects_negative():
        try:
            Order(quantity=-1)
        except ValueError:
            pass
    """, "python", [[1, 3], [6, 7], [10, 11, 12, 13]],
    """The first test patches the function it claims to test, then checks only `is not None`. The second depends on today's date and starts failing on 2030-01-01: inject or freeze the clock. The third passes even when nothing is raised: use `with pytest.raises(ValueError)`.""", t=60, d=2),

decision("d8-21", "celery", "Celery or a workflow engine",
    "An onboarding flow has 9 steps over 3 days: waiting for emails, human approval, retries and compensation. It is currently Celery chains plus a status column, and it keeps getting stuck. What next?",
    ["Add more states and a cron job that nudges stuck rows", "Move this flow to a durable workflow engine",
     "Rewrite it as one long-running Celery task", "Replace Celery with Kafka across the company"],
    1, "Long waits, human steps and compensation are what Temporal or Step Functions persist for you. Keep Celery for short, independent jobs. A better status column works too, but you'd slowly be building a workflow engine.",
    ["Separates jobs from workflows", "Durable timers and state", "Counts the cost of running a new system", "Migrates only this flow, new runs first"], t=75, d=3),

decision("d8-22", "python", "A slow endpoint",
    "A Python endpoint takes 900 ms. A teammate proposes rewriting it in Go. What do you do first?",
    ["Agree, but limit the rewrite to that endpoint", "Profile a real request and see where time goes",
     "Move it to async to make better use of the CPU", "Put a 60-second cache in front of the endpoint"],
    1, "Most slow endpoints wait on IO: N+1 queries, serial HTTP calls. A language change fixes none of that. py-spy or a trace answers it in minutes.",
    ["Measures before choosing", "Separates IO wait from CPU", "Names a tool", "Sets a target latency"], t=45),

short("d8-23", "celery", "Queue is growing",
    "Celery queue depth has been climbing for an hour. Walk through your triage.",
    """
    Arrival rate is above completion rate. Find out which side changed.
    1. Impact: which queue, age of the oldest message, is anything user-facing waiting?
    2. Are workers alive and consuming? `celery -A app inspect active` / `reserved`; check restarts and OOM kills.
    3. Did arrivals jump? A deploy, a backfill, or a retry storm (look at the retry rate).
    4. Did tasks slow down? Compare runtime p50/p95; check the database, downstream APIs and missing timeouts. All slots stuck on one slow dependency is common.
    5. Mitigate: scale workers only if the downstream can take it; otherwise shed or pause low-value tasks, move the noisy task to its own queue, purge expired work.
    6. Afterwards: alert on oldest-message age, add time limits, isolate queues.
    """,
    ["Frames it as arrival vs completion rate", "Checks workers are alive", "Looks for a retry storm or backfill", "Checks task runtime and dependencies",
     "Scaling may hurt the downstream", "Alerts on age, not just depth"], t=150),

short("d8-24", "python", "Explain the GIL to a colleague",
    "A colleague says 'Python can't do concurrency because of the GIL'. Correct them in under two minutes.",
    """
    The GIL lets one thread at a time run Python bytecode in a process. It limits CPU parallelism, not concurrency.
    - IO-bound: threads release the GIL while waiting, so threads or asyncio work well.
    - CPU-bound pure Python: use processes. NumPy and other C extensions often release the GIL, so threads can help there.
    - It doesn't make your code thread-safe: `x += 1` is several bytecodes and can lose updates.
    - Free-threaded builds (3.13+) remove the GIL, but they're a separate build and extensions must support them.
    """,
    ["Concurrency vs parallelism", "Released during IO", "Processes or C extensions for CPU work", "Not a substitute for locks", "Knows about free-threaded builds"], t=90),

config("d8-25", "python", "Resilient HTTP helper",
    "Write a Python helper `get_json(url)` using `requests` with: a reused session, connect and read timeouts, limited retries with backoff on 502/503/504 for GET, and an exception on 4xx/5xx.",
    """
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    _retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=(502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    _session = requests.Session()
    _session.mount("https://", HTTPAdapter(max_retries=_retry, pool_maxsize=20))

    def get_json(url: str) -> dict:
        resp = _session.get(url, timeout=(2, 5))
        resp.raise_for_status()
        return resp.json()
    """,
    ["Session reused across calls", "Separate connect and read timeouts", "Bounded retries with backoff", "Retries only idempotent methods",
     "raise_for_status before parsing", "TLS verification left on"], t=240),

review("d8-26", "review", "MR: FastAPI uploads", "fastapi-upload-service",
    "Open the `drills/fastapi-upload-service` MR. It lets customers upload documents and get a thumbnail. Review it.",
    ["Path traversal through the client-supplied filename",
     "Whole upload read into memory with no size limit",
     "Blocking subprocess and file IO inside `async def`",
     "Shell command built from the filename (injection)",
     "Download endpoint has no authorisation check",
     "CORS allows any origin with credentials",
     "Errors returned as HTTP 200 with internals in the message",
     "In-memory metadata dict is lost on restart and not shared between workers"],
    "All present. The filename appears in both the path and the shell command, so a single upload can run code on the server. Generate your own names and never trust the client's.", t=900),

review("d8-27", "review", "MR: nightly export", "celery-nightly-export",
    "Open the `drills/celery-nightly-export` MR. It exports customer data to a partner every night. Review it.",
    ["Two beat instances (2 replicas) will schedule everything twice",
     "Loads every customer into memory (`list(...all())`)",
     "Not idempotent: a retry uploads or appends duplicates",
     "Retries immediately with no backoff and no limit",
     "Lock has no expiry, so a crash blocks all future exports",
     "Naive local time decides 'yesterday' (timezone and DST bug)",
     "Personal data written to the log",
     "Failure is swallowed, so nobody learns the export is missing"],
    "All present. The lock without an expiry is the sneaky one: one crash and the export silently never runs again, because the 'already running' branch returns success.", t=900),

lab("d8-28", "python", "Profile, then fix",
    """Save this as `slow.py`, find the hot spot with a profiler, and make it at least 20x faster without changing the output.

    ```python
    def common(a, b):
        out = []
        for x in a:
            if x in b and x not in out:
                out.append(x)
        return out

    if __name__ == "__main__":
        a = list(range(0, 12000, 2))
        b = list(range(0, 12000, 3))
        print(len(common(a, b)))
    ```""",
    """
    python -m cProfile -s tottime slow.py | head -12
    # output stays 2000 before and after
    """,
    ["Profiled before editing", "Named the cause: `in` on a list is a linear scan", "Used sets and kept the order", "Measured the speed-up"], t=300,
    model="""
    def common(a, b):
        b = set(b)
        return list(dict.fromkeys(x for x in a if x in b))
    """),
]
