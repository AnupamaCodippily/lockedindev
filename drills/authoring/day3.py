from common import *

DAY = 3
THEME = "Python & Celery: async work that doesn't double-charge"

ITEMS = [
mcq("d3-01", "celery", "acks_late",
    "What does `task_acks_late=True` change?",
    ["Tasks are acknowledged before execution", "The message is acked after the task finishes, so a worker crash mid-task causes redelivery — tasks must be idempotent",
     "Results are stored later", "Retries are delayed"],
    1, "Default is ack-on-receive (at-most-once if the worker dies). acks_late gives at-least-once; pair with `task_reject_on_worker_lost=True` and idempotent tasks.", t=20, d=1),

mcq("d3-02", "celery", "Prefetch starvation",
    "Worker concurrency 4, default prefetch multiplier. Queue has a mix of 10-minute and 1-second tasks. Short tasks sit waiting while other workers idle. Fix?",
    ["Increase concurrency to 64", "`worker_prefetch_multiplier=1` (with acks_late) and/or route long tasks to their own queue",
     "Use the eventlet pool", "Lower the result_expires"],
    1, "Default multiplier 4 → each process reserves up to 4 messages, so short tasks get stuck behind a long one already reserved. Prefetch 1 + separate queues/workers for long jobs fixes it.", t=30, d=2),

bug("d3-03", "celery", "Billing task",
    "Click every line that will cause duplicate charges, stale data or a stuck worker.",
    """
    @app.task(bind=True, autoretry_for=(Exception,), max_retries=5)
    def charge_customer(self, invoice):
        customer = invoice.customer
        result = stripe.Charge.create(amount=invoice.total, customer=customer.stripe_id)
        invoice.status = "PAID"
        invoice.save()
        receipt = send_receipt.delay(invoice.id).get()
        return receipt
    """, "python", [[1], [2], [4], [7]],
    """1: retrying on *any* Exception for a non-idempotent charge → double charges (retry after the charge succeeded but save failed). 2: passing the ORM object — it's pickled/serialised at enqueue time, so the task acts on stale state; pass `invoice_id` and reload. 4: no idempotency key on the charge. 7: `.get()` inside a task blocks a worker slot waiting on another task — deadlock risk when all slots wait (Celery raises by default). Use a chain/callback.""", t=75, d=2),

mcq("d3-04", "celery", "result.get() in a task",
    "Why does Celery warn 'Never call result.get() within a task'?",
    ["It's slow", "Workers block waiting on subtasks that may need those same worker slots → pool exhaustion/deadlock",
     "Results aren't serialisable", "It disables retries"],
    1, "Compose with `chain`, `group`, `chord` or a callback instead of blocking.", t=15, d=1),

mcq("d3-05", "celery", "Redis visibility_timeout",
    "Redis broker, default visibility_timeout (1 hour). You schedule tasks with `countdown=2*3600`. What can happen?",
    ["Nothing — countdown is handled client-side", "The unacked message is redelivered after the visibility timeout, so the task can execute more than once",
     "Task is dropped", "Beat restarts"],
    1, "With Redis/SQS transports, reserved-but-unacked messages are restored after visibility_timeout. ETA/countdown longer than that, or long tasks with acks_late, get duplicated. Raise it above your max ETA/runtime, or schedule differently.", t=30, d=3),

decision("d3-06", "celery", "Broker choice for billing",
    "New billing workflow on Celery: must not lose tasks, moderate volume (~200/s peaks), team runs on AWS. Broker?",
    ["Redis (already used as cache) — fastest to set up",
     "RabbitMQ or SQS: durable queues and proper acks; keep Redis for caching",
     "Postgres via Kombu SQLAlchemy transport",
     "In-memory transport with frequent snapshots"],
    1, "Redis-as-broker works but persistence/failover semantics are weaker and visibility-timeout quirks apply. For money, prefer a durable broker; on AWS, SQS (managed) or Amazon MQ/RabbitMQ. Either way design tasks idempotent.",
    ["Durability argument", "Operational cost/managed option", "Still requires idempotent tasks"], t=75),

short("d3-07", "celery", "Idempotent 'send invoice' task",
    "Design `send_invoice(invoice_id)` so it can safely run 2–3 times (acks_late redelivery, retries) without sending duplicate emails.",
    """
    - Pass only `invoice_id`; reload state inside the task.
    - Use a state machine on the row: atomically claim `UPDATE invoices SET email_status='SENDING' WHERE id=:id AND email_status='PENDING'`; if 0 rows, exit (someone else has it / done).
    - Call the provider with an idempotency key derived from invoice_id (most ESPs/payment APIs support it), then mark `SENT`.
    - On crash between send and mark: the idempotency key makes the resend a no-op; a sweeper resets stale `SENDING` older than N minutes.
    - Alternatively: transactional outbox — the business transaction writes an outbox row; a relay publishes; consumers dedupe by message id (unique constraint).
    """,
    ["IDs not objects", "Atomic claim / unique constraint", "Provider idempotency key",
     "Handles crash between side effect and state write", "Mentions outbox or dedupe table"], t=180, d=3),

mcq("d3-08", "celery", "Retry with backoff",
    "Which task decorator gives exponential backoff with jitter for transient HTTP errors only?",
    ["`@app.task(max_retries=10)`",
     "`@app.task(autoretry_for=(requests.ConnectionError, requests.Timeout), retry_backoff=True, retry_jitter=True, max_retries=6)`",
     "`@app.task(rate_limit='10/s')`",
     "`@app.task(acks_late=True)`"],
    1, "Retry only on errors that are transient; backoff + jitter avoids synchronized retry storms. (retry_jitter defaults to True when backoff is on.)", t=25, d=2),

mcq("d3-09", "celery", "soft vs hard time limit",
    "`soft_time_limit=50, time_limit=60`. What happens at 50s and at 60s?",
    ["Both kill the process", "50s: SoftTimeLimitExceeded raised inside the task (you can clean up); 60s: the worker process is killed and replaced",
     "50s: warning log; 60s: retry", "Nothing unless acks_late"],
    1, "Soft limit lets you catch and clean up; hard limit is the safety net.", t=20, d=1),

mcq("d3-10", "python", "GIL",
    "You need to resize 10,000 images (CPU-bound) in Python. Which gives real parallel speedup on CPython (with the GIL)?",
    ["ThreadPoolExecutor(32)", "asyncio.gather", "ProcessPoolExecutor / multiprocessing (or Celery prefork)", "More `await`s"],
    2, "The GIL lets one thread run Python bytecode at a time; threads help IO-bound work. (C extensions that release the GIL, e.g. Pillow ops, numpy, can parallelise in threads — and free-threaded 3.13+ builds change this, but aren't the default.)", t=20, d=1),

mcq("d3-11", "python", "Blocking call in async",
    "FastAPI `async def` endpoint calls `requests.get(...)` (1s). Under 50 concurrent requests latency is ~50s. Why?",
    ["requests is slow", "Blocking call in the event loop thread serialises all requests; use httpx.AsyncClient, or `await asyncio.to_thread(...)`, or a plain `def` endpoint",
     "FastAPI has a 1-worker limit", "Uvicorn needs --reload"],
    1, "One event loop, one thread: any blocking call stalls everything. FastAPI runs plain `def` endpoints in a threadpool, which is why switching to `def` also helps.", t=25, d=2),

bug("d3-12", "python", "Asyncio footguns",
    "Click the lines that are bugs.",
    """
    import asyncio, time

    async def fetch(client, url):
        resp = client.get(url)
        return resp.json()

    async def main(urls):
        async with httpx.AsyncClient() as client:
            for u in urls:
                asyncio.create_task(fetch(client, u))
            time.sleep(5)
    """, "python", [4, 10, 11],
    """4: missing `await` — returns a coroutine, `.json()` fails. 10: fire-and-forget tasks with no reference can be garbage-collected mid-flight, and exceptions are lost; keep them and `await asyncio.gather(...)` (or TaskGroup). 11: `time.sleep` blocks the loop — and the client closes before tasks finish anyway.""", t=60),

bug("d3-13", "python", "Generator consumed twice",
    "`report()` returns an empty average sometimes and hides errors. Click the bugs.",
    """
    def rows(path):
        with open(path) as f:
            for line in f:
                yield parse(line)

    def report(path):
        data = rows(path)
        total = sum(r.amount for r in data)
        count = len(list(data))
        try:
            return total / count
        except Exception:
            return 0
    """, "python", [9, [12, 13]],
    """9: `data` is a generator already exhausted by line 8 → count is 0. Materialise once (`list(rows(path))`) or count in the same pass. 12–13: catching all exceptions hides real errors (bad parse, IO) as 0 — catch ZeroDivisionError only, or handle empty input explicitly.""", t=45),

mcq("d3-14", "python", "dataclass default",
    "`@dataclass class Job: tags: list = []` — what happens?",
    ["Works, shared list", "ValueError at class definition — use `field(default_factory=list)`", "Each instance gets a new list", "TypeError on init"],
    1, "dataclasses detect mutable defaults (list/dict/set) and refuse them.", t=15, d=1),

short("d3-15", "celery", "Worker memory creep",
    "Celery workers grow from 300 MB to 3 GB over 6 hours and get OOM-killed. Immediate mitigation and real fix?",
    """
    Mitigate: `worker_max_tasks_per_child=N` and/or `worker_max_memory_per_child=<KB>` so prefork children recycle; set container memory limits with headroom.
    Find: which task correlates (per-task memory logging, tracemalloc snapshots diff, memray), common culprits: module-level caches/lists that grow, ORM session/identity map not cleared, large results kept in memory, lru_cache on methods, C-extension leaks.
    Fix the leak; keep recycling as a safety net.
    """,
    ["max_tasks_per_child / max_memory_per_child", "Profiling tool (tracemalloc/memray)",
     "Names typical culprits", "Recycling is mitigation, not the fix"], t=120),

mcq("d3-16", "celery", "Chords",
    "Which is required for a `chord(header)(callback)` to work?",
    ["A result backend", "acks_late", "RabbitMQ", "Beat"],
    0, "The chord callback fires when all header results are in, which requires a result backend. If any header task fails, the callback gets a ChordError — handle with error callbacks.", t=15, d=2),

decision("d3-17", "celery", "Fan-out 1M items",
    "Nightly job must re-embed 1,000,000 documents via an API limited to 100 req/s (batch size up to 96 docs). Design?",
    ["Enqueue 1,000,000 tasks, one per doc",
     "Enqueue ~10,500 tasks of 96 IDs each, rate-limited per worker so the fleet stays under the API limit, with retries + a progress table",
     "One giant task that loops over everything",
     "Run it synchronously in the web process overnight"],
    1, "Batching matches the API's batch size, cuts broker overhead 96×, and keeps retry granularity sane. Note `rate_limit` in Celery is per worker, not global — compute per-worker limits or use a shared token bucket. A progress table makes it resumable.",
    ["Batches sized to API", "Global rate limit awareness", "Resumable/progress", "Idempotent writes"], t=90, d=3),

mcq("d3-18", "celery", "Two beat instances",
    "You run `celery beat` in each of 3 replicas. Scheduled jobs run 3×. Fix?",
    ["Use `--detach`", "Run exactly one beat (separate deployment, replicas=1) or a locking scheduler (e.g. RedBeat)",
     "Set `beat_max_loop_interval`", "Use crontab() instead of timedelta"],
    1, "Beat is a single scheduler by design. Also make the scheduled tasks idempotent in case of overlap.", t=15, d=1),

config("d3-19", "celery", "Reliable long-task config",
    "Write the Celery config for a worker that runs 2–20 minute report tasks on Redis without losing or double-running them silently.",
    """
    broker_url = "redis://redis:6379/0"
    result_backend = "redis://redis:6379/1"
    task_acks_late = True
    task_reject_on_worker_lost = True
    worker_prefetch_multiplier = 1
    task_soft_time_limit = 25 * 60
    task_time_limit = 30 * 60
    broker_transport_options = {"visibility_timeout": 60 * 60}  # > max runtime
    task_routes = {"reports.*": {"queue": "reports"}}
    worker_max_tasks_per_child = 50
    # tasks themselves: idempotent, take IDs, retry only transient errors
    """,
    ["acks_late + reject_on_worker_lost", "prefetch 1", "soft + hard time limits",
     "visibility_timeout > max runtime", "Dedicated queue/routing", "Idempotency noted"], t=240),

review("d3-20", "review", "MR: billing tasks", "celery-billing-tasks",
    "Open `drills/celery-billing-tasks` MR in GitLab and review. Tick what you caught.",
    ["ORM object passed as task argument",
     "Non-idempotent charge with retries",
     "autoretry_for=(Exception,)",
     "result.get() inside a task",
     "No time limits on a long task",
     "Countdown longer than visibility_timeout",
     "Module-level list growing forever (leak)",
     "Secret key hard-coded"],
    "All present in the diff. The non-idempotent charge + broad autoretry is the money bug.", t=900),

lab("d3-21", "celery", "Reproduce prefetch starvation",
    """The lab runs **two** Celery workers (`worker` service, 2 replicas), each with concurrency 1 and default settings.
    1. `docker compose -f lab/docker-compose.lab.yml exec worker python enqueue.py` — enqueues slow(30s), 10 fast, slow, 10 fast.
    2. `docker compose -f lab/docker-compose.lab.yml logs -f worker` — note the worst `end-to-end` time of a fast task.
    3. Recreate the workers with the fix and rerun:
       `ACKS_LATE=1 CELERY_ARGS=--prefetch-multiplier=1 docker compose -f lab/docker-compose.lab.yml up -d --force-recreate worker`
    4. Bonus: try `--prefetch-multiplier=1` *without* `ACKS_LATE=1`. Why is it only partly fixed?
    Write one sentence explaining each result.""",
    """
    docker compose -f lab/docker-compose.lab.yml logs worker | grep "fast #" | sort -k6 -n | tail -3
    # before: a few fast tasks take ~30s end-to-end (reserved behind a slow one)
    # after:  every fast task finishes within ~1-2s
    """,
    ["Saw fast tasks stuck behind a slow one on the other worker", "Applied prefetch=1 + acks_late",
     "Measured before/after", "Explained: early ack frees the prefetch slot, so the busy worker still reserves one more"], t=600),

mcq("d3-22", "python", "Context manager suppressing errors",
    "A custom context manager's `__exit__` returns `True`. Effect?",
    ["Nothing", "Any exception raised in the with-block is suppressed", "It re-raises", "It retries the block"],
    1, "A truthy return from __exit__ swallows the exception. Classic accidental bug in hand-written managers.", t=15, d=2),

mcq("d3-23", "python", "lru_cache on methods",
    "`@functools.lru_cache` on an instance method of a short-lived class. Risk?",
    ["None", "The cache holds `self` as part of the key, keeping every instance alive (memory leak), and it's shared across instances",
     "It's not thread-safe", "It only caches the first call"],
    1, "Use `functools.cached_property`, a per-instance dict, or cache a module-level function keyed on plain values.", t=20, d=2),

short("d3-24", "python", "Stuck Python process in prod",
    "A Python worker is alive but processing nothing. How do you see what it's doing without restarting it?",
    """
    - `py-spy dump --pid <pid>` (stacks of all threads, no restart; needs ptrace cap in containers: SYS_PTRACE). `py-spy top` for a live view.
    - If faulthandler was enabled: `kill -SIGUSR1` style registration (`faulthandler.register`) dumps tracebacks.
    - Check what it's blocked on: `strace -p` / `ss -tp` for sockets with no timeout, DB locks (pg_stat_activity), a held lock.
    - Typical root cause: network call without a timeout. Fix: timeouts everywhere + soft time limits.
    """,
    ["py-spy dump", "Knows container ptrace caveat", "Checks sockets/locks", "Missing timeout as prime suspect"], t=120),

mcq("d3-25", "python", "copy vs deepcopy",
    "`a = [[0]*3]*3; a[0][0] = 1; print(a)`",
    ["[[1,0,0],[0,0,0],[0,0,0]]", "[[1,0,0],[1,0,0],[1,0,0]]", "Error", "[[1,1,1],[0,0,0],[0,0,0]]"],
    1, "`[row]*3` repeats a reference to the same inner list. Use `[[0]*3 for _ in range(3)]`.", t=20, d=1),
]
