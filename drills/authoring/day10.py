from common import *

DAY = 10
THEME = "Staff gauntlet II: databases, distributed systems, leadership"

ITEMS = [
mcq("d10-01", "systems", "Composite index order",
    "Query: `WHERE tenant_id = ? AND created_at > ? ORDER BY created_at`. Which B-tree index fits best?",
    ["(created_at, tenant_id)", "(tenant_id, created_at)", "Two single-column indexes", "(tenant_id) INCLUDE (created_at)"],
    1, "Equality columns first, then the range/sort column. The scan reads one contiguous slice already in order. INCLUDE columns aren't ordered, so they don't help the range or the sort.", t=20, d=1),

mcq("d10-02", "systems", "Index that isn't used",
    "There's an index on `email`, but `WHERE lower(email) = 'a@b.c'` does a sequential scan. Fix?",
    ["Run REINDEX on the table", "Create an index on lower(email)", "Set enable_seqscan to off", "Raise the column's statistics target"],
    1, "The index stores `email`, not `lower(email)`. An expression index (unique, if emails must be) matches the predicate. `citext` is another option.", t=15, d=1),

mcq("d10-03", "systems", "ALTER TABLE froze the site",
    "Adding a nullable column in Postgres is instant, yet running it froze all reads for a minute. Why?",
    ["Postgres rewrote the table to add the NULLs", "It waited behind a long query, and others queued behind it",
     "Autovacuum restarted because the schema changed", "Every prepared statement had to be planned again"],
    1, "ALTER needs ACCESS EXCLUSIVE. While it waits for a long transaction, all new queries on the table queue behind it. Set `lock_timeout` to a couple of seconds and retry.", t=30, d=3),

mcq("d10-04", "systems", "Adding an index live",
    "You need a new index on a busy 200M-row Postgres table. What's the safe way?",
    ["CREATE INDEX inside the migration's transaction", "CREATE INDEX CONCURRENTLY", "CREATE INDEX with a low lock_timeout", "ALTER TABLE ... ADD CONSTRAINT UNIQUE"],
    1, "A plain CREATE INDEX blocks writes for the whole build. CONCURRENTLY doesn't, but it can't run inside a transaction, and a failure leaves an INVALID index to drop.", t=15, d=1),

mcq("d10-05", "systems", "Write skew",
    "Two doctors are on call. Each transaction checks 'at least 2 on call', then removes itself. Both commit under REPEATABLE READ in Postgres, leaving nobody. Which level prevents it?",
    ["READ COMMITTED", "SERIALIZABLE", "REPEATABLE READ with a retry loop", "None: it needs a distributed lock"],
    1, "Each transaction updates a different row, so snapshot isolation sees no conflict. SERIALIZABLE detects the dependency and aborts one, so your code must retry. Locking the rows it read (`FOR UPDATE`) also works.", t=35, d=3),

mcq("d10-06", "systems", "Offset paging",
    "`LIMIT 20 OFFSET 400000` takes 3 seconds even with an index on the sort key. Why?",
    ["The planner ignores indexes when OFFSET is used", "It reads and throws away 400,000 rows first",
     "OFFSET forces an on-disk sort", "Counting the total rows dominates the time"],
    1, "Use keyset pagination: `WHERE (created_at, id) < (?, ?) ORDER BY created_at DESC, id DESC LIMIT 20`. It's also stable while rows are being inserted.", t=20, d=1),

mcq("d10-07", "systems", "Table bloat",
    "A small, heavily updated Postgres table has grown to 40 GB. Autovacuum runs but frees nothing. Likely cause?",
    ["fillfactor is set to 100 on the table", "An old transaction is still open",
     "The table is missing its primary key", "WAL archiving is lagging behind"],
    1, "Vacuum can't remove row versions that some snapshot might still see. Look in pg_stat_activity for `idle in transaction`, and also at stale replication slots and prepared transactions.", t=30, d=3),

mcq("d10-08", "systems", "Kafka parallelism",
    "A topic has 6 partitions. You scale the consumer group from 6 to 12 instances to cut lag. What happens?",
    ["Throughput doubles", "Six instances sit idle", "Each partition is read by two instances", "Kafka adds six partitions automatically"],
    1, "Within a group, a partition has at most one consumer. Add partitions (which changes the key-to-partition mapping) or process faster inside each consumer.", t=15, d=1),

mcq("d10-09", "systems", "Quorum",
    "With N=3 replicas, which setting guarantees a read overlaps the latest acknowledged write?",
    ["W=1, R=1", "W=2, R=2", "W=1, R=2", "W=2, R=1"],
    1, "You need R + W > N. 2+2 > 3 overlaps in at least one replica, and still tolerates one node down for both reads and writes.", t=15, d=2),

mcq("d10-10", "systems", "Expired lock holder",
    "Worker A takes a Redis lock with a 30s TTL, pauses for 40s in GC, and then writes. Worker B now holds the lock. What prevents A's stale write?",
    ["A longer TTL on the lock", "A fencing token checked by the storage", "Taking the lock on a majority of Redis nodes", "Releasing it with a compare-and-delete script"],
    1, "A can't know its lock expired. A number that increases with each grant lets the storage reject the older holder. A longer TTL only makes the overlap rarer.", t=30, d=3),

mcq("d10-11", "systems", "Circuit breaker",
    "What does a circuit breaker add that timeouts and retries don't?",
    ["It guarantees that the request will eventually succeed", "It stops calling a failing dependency for a while",
     "It balances load across healthy instances", "It queues requests until the dependency recovers"],
    1, "Failing fast frees your threads and gives the dependency room to recover. Half-open probes test whether it's back.", t=15, d=1),

mcq("d10-12", "systems", "Timeout budget",
    "Gateway timeout is 3s. Service A calls B with a 5s timeout and 2 retries. What's wrong?",
    ["Nothing, because the gateway handles the slow cases", "A keeps working long after the caller has gone",
     "B's timeout must equal the gateway's timeout exactly", "Retries should be handled by the gateway instead"],
    1, "Worst case, A works for 15 s on a request abandoned at 3 s, right when the system is overloaded. Inner timeouts, including retries, must fit inside the outer one. Better, propagate a deadline.", t=20, d=2),

mcq("d10-13", "systems", "Average of percentiles",
    "Ten hosts each report their p99 latency. How do you get the service's p99?",
    ["Average the ten p99 values", "Merge the hosts' histograms, then compute it",
     "Take the highest of the ten values", "Weight each p99 by the host's request count"],
    1, "Percentiles can't be averaged, even with weights. Export histogram buckets (or sketches) and aggregate those.", t=15, d=2),

mcq("d10-14", "systems", "Fan-out tail",
    "A page calls 100 backends in parallel and waits for all. Each has a 1% chance of taking over a second. About how many page loads take over a second?",
    ["1%", "63%", "10%", "99%"],
    1, "1 - 0.99^100 is about 0.63. Fan-out turns rare tail latency into the normal case. Hedged requests, partial results and smaller fan-out all help.", t=25, d=2),

mcq("d10-15", "systems", "Worth a page?",
    "Which alert is worth waking someone at 3 am?",
    ["CPU above 80% on one of twelve hosts", "Checkout error budget burning 14x too fast",
     "Disk at 70%, growing 1% each week", "One pod restarted twice in the past hour"],
    1, "Page on symptoms users feel that need action now. The others belong on a ticket or a dashboard. A 14.4x burn rate uses about 2% of a 30-day budget in an hour.", t=15, d=1),

bug("d10-16", "systems", "Migration script",
    "This runs against a busy 80M-row Postgres table during the day, while the old code is still running. Click the lines that will hurt.",
    """
    BEGIN;
    ALTER TABLE orders ADD COLUMN region text;
    UPDATE orders SET region = 'eu' WHERE region IS NULL;
    ALTER TABLE orders ALTER COLUMN region SET NOT NULL;
    CREATE INDEX idx_orders_region ON orders (region);
    ALTER TABLE orders DROP COLUMN legacy_code;
    COMMIT;
    """, "sql", ["UPDATE orders SET", "SET NOT NULL", "CREATE INDEX", "DROP COLUMN legacy_code"],
    """In one transaction, the ALTER's exclusive lock is held until COMMIT, so everything after it is downtime. Backfill 80M rows in batches outside the transaction. `SET NOT NULL` scans the table, and old code that doesn't write `region` will fail: add a `CHECK ... NOT VALID`, validate it later. Build the index CONCURRENTLY. Drop the column in a later release, once nothing reads it.""", t=75, d=3),

bug("d10-17", "systems", "Report queries",
    "Three queries on a large orders table. Click the lines that give wrong results or can't use an index.",
    """
    -- customers with no orders
    SELECT id FROM customers
    WHERE id NOT IN (SELECT customer_id FROM orders);

    -- orders placed today (index on created_at)
    SELECT * FROM orders
    WHERE date(created_at) = current_date;

    -- all customers, with their paid orders if any
    SELECT c.id, o.total
    FROM customers c
    LEFT JOIN orders o ON o.customer_id = c.id
    WHERE o.status = 'PAID';
    """, "sql", ["NOT IN", "date(created_at)", "WHERE o.status = 'PAID'"],
    """If any `customer_id` is NULL, `NOT IN` returns no rows at all: use `NOT EXISTS`. Wrapping the column in `date()` can't use the plain index: use a range, `created_at >= current_date AND created_at < current_date + 1`. Filtering the right-hand table in WHERE drops the NULL rows and turns the LEFT JOIN into an inner join: move the condition into ON.""", t=60, d=2),

bug("d10-18", "systems", "Webhook receiver",
    "This handles payment webhooks. Click the lines that cause fraud, duplicates or lost events.",
    """
    @app.post("/webhooks/pay")
    def webhook(request):
        event = request.json()
        if event["secret"] == WEBHOOK_SECRET:
            order = Order.get(event["order_id"])
            order.credit += event["amount"]
            order.save()
            send_receipt(order)
        return {"ok": True}, 200
    """, "python", ['event["secret"]', "order.credit +=", "send_receipt(order)", "return {"],
    """A secret in the body proves nothing about the contents, and `==` leaks timing: verify an HMAC of the raw body and a timestamp with a constant-time compare. Providers redeliver, so `+=` double-credits: dedupe on event ID (and make the update atomic). Sending mail inline makes the provider time out and retry: queue it. Returning 200 when verification failed tells the sender all is well and hides the problem: return 401.""", t=60, d=2),

bug("d10-19", "systems", "Retry helper",
    "Everyone imports this helper. Click the lines that turn a small outage into a large one.",
    """
    def call(fn, *args):
        delay = 1
        for i in range(8):
            try:
                return fn(*args)
            except Exception as e:
                log.warning("retry %s", i)
                time.sleep(delay)
                delay = delay * 2
        return None
    """, "python", ["range(8)", "except Exception", ["time.sleep(delay)", "delay = delay * 2"], "return None"],
    """Eight tries multiply load on a struggling dependency, and more so when callers at each layer do it too: use 2-3 with a retry budget. Catching everything retries 400s and bugs that can't succeed, and repeats non-idempotent writes. No jitter means clients retry in step; no cap means the thread sleeps for over 4 minutes. Returning None hides the failure: re-raise the last error.""", t=50, d=2),

decision("d10-20", "systems", "Splitting the monolith",
    "Four teams share one monolith. Releases queue up behind each other, and leadership asks for microservices. What do you recommend?",
    ["Split along entity lines: users, orders, products", "Enforce modules first, then extract the one that blocks releases most",
     "Rewrite as services over two quarters with a feature freeze", "Decline: a monolith always beats microservices for this size"],
    1, "The pain is release coupling, so target that. Clean modules show where the real boundaries are while mistakes are still cheap. Splitting by entity tends to give chatty services that must deploy together.",
    ["Names the actual problem", "Boundaries by capability or team", "Data ownership", "Counts operational cost", "A measure of success, such as lead time"], t=75, d=3),

decision("d10-21", "systems", "Rollback or fix forward",
    "Ten minutes after a deploy, checkout errors go from 0.1% to 4%. An engineer says they can see the bug and will have a fix in 15 minutes. You're incident lead. What now?",
    ["Give them the 15 minutes, as they know the cause", "Roll back now, then fix without pressure",
     "Scale up the service while they write the fix", "Turn checkout off until the fix is deployed"],
    1, "Rolling back is fast and predictable. '15 minutes' under pressure tends to grow, and the fix is itself an untested deploy. The exception is when rollback isn't safe, such as after a one-way migration. That's why migrations stay backward compatible.",
    ["Mitigate before diagnosing", "Checks rollback is safe", "Communicates status", "Keeps evidence for later", "Verifies recovery in metrics"], t=45),

decision("d10-22", "systems", "Shared library or service",
    "Six services in two languages each implement pricing rules, and they've drifted apart. Rules change weekly. How do you centralise them?",
    ["A shared library in each language", "A pricing service that owns the rules", "Copy the best version into all six services", "Database stored procedures used by every service"],
    1, "Weekly changes with a library mean six upgrades and version skew, twice over with two languages. A service gives one source of truth, at the cost of latency and an availability dependency, so plan for caching and a fallback.",
    ["Rate of change drives the choice", "Version skew", "Latency and availability cost", "Fallback behaviour", "An owner for the service"], t=60, d=3),

decision("d10-23", "review", "Disagreeing with a principal",
    "A principal engineer's design uses a new database you think is unjustified. The review is tomorrow. What do you do?",
    ["Raise it in the meeting, so everyone hears the concern", "Talk to them today, with numbers and specific questions",
     "Approve it, and note your doubts in the comments", "Ask your manager to raise it with theirs"],
    1, "A private conversation first gives you missing context and gives them room to change course. Bring evidence: the load today, what the current database handles, what running the new one costs. If you still disagree, say so in the review and then commit to the decision.",
    ["Asks before asserting", "Evidence, not taste", "States what would change your mind", "Disagree and commit"], t=60),

short("d10-24", "systems", "Design a rate limiter",
    "Design a rate limiter for a public API: 100 requests/min per API key, 20 stateless gateway instances. Cover algorithm, storage, failure mode and client contract.",
    """
    Algorithm: token bucket (allows short bursts, two numbers per key) or sliding-window counter. Plain fixed windows allow 2x at the boundary.
    Storage: Redis, updated atomically in one Lua script, with a TTL on each key. Take the time from Redis, so gateway clock skew doesn't matter.
    Latency: one round trip per request in the same zone. At higher scale, lease small batches of tokens to each gateway and accept slight over-admission.
    Failure: if Redis is down, fail open with a coarse local limit for general traffic; fail closed only where abuse is worse than downtime, such as login. Use a short timeout.
    Contract: 429 with Retry-After and remaining-quota headers. Key on the authenticated API key, not on IP.
    Operate: metrics on rejections by key, per-customer overrides, and a dry-run mode before enforcing.
    """,
    ["Names an algorithm and its trade-off", "Atomic update in shared storage", "Explicit fail-open or fail-closed choice", "429 + Retry-After", "Identity isn't spoofable",
     "Handles latency or hot keys", "Metrics or dry-run rollout"], t=240, d=3),

short("d10-25", "systems", "Write the incident update",
    "Checkout has been failing for about 30% of customers for 20 minutes. The cause is unknown and a rollback is in progress. Write the update for executives and support, in five sentences at most.",
    """
    Since 14:05 UTC, about 30% of customers have been unable to complete checkout. Browsing, existing orders and refunds are unaffected.
    We don't know the cause yet. We're rolling back the 13:55 release and expect to know by 14:35 whether that fixes it.
    Support: please ask affected customers to retry after 14:45; no one has been charged for a failed order, as far as we can see so far.
    Next update at 14:40, or sooner if things change.
    """,
    ["Customer impact first, with a number", "Start time with a time zone", "Says plainly that the cause is unknown", "Current action", "When the next update comes", "No jargon, blame or guesses stated as fact"], t=150),

short("d10-26", "systems", "Blameless postmortem",
    "An engineer ran a delete against production, believing it was staging. Write three action items that would prevent a repeat, and explain why 'be more careful' isn't one.",
    """
    Being careful doesn't scale: anyone tired or rushed will eventually repeat it, and the system let one command do the damage.
    1. Remove the ability: read-only production access by default; writes need time-limited elevation or a reviewed script. (Owner, date.)
    2. Make the mistake obvious: separate credentials and hosts per environment, and a red production prompt, so staging habits don't work in production.
    3. Limit the damage: point-in-time recovery tested quarterly with a measured restore time, and guards that stop deletes over N rows without confirmation.
    Also look at detection: how long until we noticed, and who told us?
    """,
    ["Focuses on the system, not the person", "Prevention through access control", "Makes the environment obvious", "Tested recovery", "Actions have owners and dates", "Considers detection time"], t=180),

config("d10-27", "systems", "Safe column rename in SQL",
    "`users.name` must become `users.full_name` on a busy Postgres table, with no downtime and rolling deploys. Write the SQL for each release, and say what the application does in each.",
    """
    -- Release 1: expand. App writes both columns, still reads name.
    SET lock_timeout = '2s';
    ALTER TABLE users ADD COLUMN full_name text;

    -- Backfill in batches after release 1 is fully out; repeat until 0 rows.
    UPDATE users SET full_name = name
    WHERE id IN (
      SELECT id FROM users
      WHERE full_name IS NULL AND name IS NOT NULL
      LIMIT 5000
      FOR UPDATE SKIP LOCKED
    );

    -- Verify: must return 0.
    SELECT count(*) FROM users WHERE full_name IS DISTINCT FROM name;

    -- Release 2: app reads full_name, still writes both, so release 1 can be rolled back to.
    -- Release 3: app stops using name. If name is NOT NULL, relax it before this release:
    ALTER TABLE users ALTER COLUMN name DROP NOT NULL;

    -- Release 4: contract, once no running code uses name.
    SET lock_timeout = '2s';
    ALTER TABLE users DROP COLUMN name;
    """,
    ["Adds the new column first", "Dual writes before the backfill", "Batched backfill", "Verifies before switching reads", "Reads switch in their own release", "Drop comes last, after a rollback window", "lock_timeout on DDL"], t=360, d=3),

review("d10-28", "review", "MR: wallet transfers", "wallet-transfer-sql",
    "Open the `drills/wallet-transfer-sql` MR. It adds money transfers between wallets, with a migration. Review it as the final approver.",
    ["Balance check and update aren't atomic (overdraft race)",
     "Debit and credit commit separately, so money can vanish",
     "No idempotency key on a retried request",
     "Amount can be negative or zero",
     "Money stored as float",
     "Sender not checked against the logged-in user",
     "Index created without CONCURRENTLY on a live table",
     "Column dropped in the same release as the code change",
     "Ledger rows can be changed by cascade (ON DELETE CASCADE)"],
    "All present. A negative amount pulls money out of the other person's wallet, and nothing checks who's asking. Put a CHECK constraint under the application code as well, so the database refuses a negative balance.", t=900),

review("d10-29", "review", "MR: Kafka order consumer", "kafka-order-consumer",
    "Open the `drills/kafka-order-consumer` MR. It replaces a nightly batch with streaming. Timebox: 15 minutes.",
    ["Not idempotent: a redelivered event reserves stock twice",
     "Poison message blocks the partition forever (endless retry, no DLQ)",
     "Slow HTTP call per record can exceed max.poll.interval.ms and trigger rebalances",
     "Random group.id on each start, so offsets are never resumed",
     "auto.offset.reset=latest silently skips the backlog",
     "Producer uses a random key, so an order's events lose their ordering",
     "Producer acks=0 can drop events silently",
     "No consumer-lag metric or graceful shutdown"],
    "All present. The random group id plus `latest` is quiet data loss on every deploy: anything produced while the consumer restarts is never read. Don't count auto-commit as a bug here: offsets commit on the next `poll()`, after this single-threaded loop has handled the batch. It would lose messages if records were handed to another thread.", t=900),
]
