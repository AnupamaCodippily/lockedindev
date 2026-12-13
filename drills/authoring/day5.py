from common import *

DAY = 5
THEME = "Staff gauntlet: contention, incidents, decisions"

ITEMS = [
short("d5-01", "systems", "Latency incident triage",
    "10 minutes after a deploy, p99 goes 80 ms → 2 s, error rate slightly up, CPU *down*. You're on call. What do you do in the first 15 minutes, in order?",
    """
    1. Mitigate first: roll back the deploy (or flip the feature flag) — don't debug in prod while users burn. Announce in the incident channel.
    2. Confirm recovery on the dashboards (p99, errors, saturation).
    3. Then diagnose with the bad version on a canary/staging: low CPU + high latency = waiting, not computing → lock contention, pool exhaustion, a slow/new downstream call, missing timeout, N+1 added.
    4. Evidence: thread dumps / py-spy, pool metrics, traces showing where time goes, diff of the deploy (config + deps, not just code).
    5. Write up timeline + follow-ups (missing alert? canary would have caught it?).
    """,
    ["Rollback/mitigate first", "Communicates", "Low CPU ⇒ waiting (locks/pools/IO)", "Uses traces/dumps/metrics", "Checks config/deps diff, postmortem"], t=150, d=3),

mcq("d5-02", "systems", "Little's Law",
    "A service handles 400 req/s with mean latency 250 ms. Average number of in-flight requests?",
    ["40", "100", "160", "1,600"],
    1, "L = λ × W = 400 × 0.25 = 100. Use it to size thread pools and connection pools.", t=20, d=1),

mcq("d5-03", "systems", "Pool math",
    "Every request holds a DB connection for 50 ms. Hikari pool = 10. Max sustainable DB-bound throughput per instance?",
    ["50 rps", "200 rps", "500 rps", "2,000 rps"],
    1, "Each connection serves 1/0.05 = 20 req/s → 10 × 20 = 200 rps. Past that, requests queue for connections and latency climbs.", t=30, d=2),

bug("d5-04", "java", "Global lock",
    "Under load, p99 is high and throughput stops scaling with more threads. Click the line causing it.",
    """
    @Service
    public class TokenService {
        private final Object lock = new Object();
        private String token;
        private Instant expiry = Instant.EPOCH;

        public String token() {
            synchronized (lock) {
                if (Instant.now().isAfter(expiry)) {
                    var t = authClient.fetchToken();   // ~50ms HTTP call
                    token = t.value();
                    expiry = t.expiresAt();
                }
                return token;
            }
        }
    }
    """, "java", [[8]],
    "Every request takes the same lock even when the token is valid, so all requests serialise; at expiry, everyone queues behind a 50 ms HTTP call made while holding the lock. Read a volatile token on the fast path and lock only to refresh (or refresh asynchronously before expiry).", t=45, d=2),

mcq("d5-05", "systems", "Contention signature",
    "Which combination most strongly suggests lock or pool contention rather than a CPU problem?",
    ["High CPU, high latency", "Low CPU, high latency, many threads BLOCKED/WAITING", "High GC, low latency", "High network, low latency"],
    1, "If nothing is computing and things are slow, work is waiting on something: a lock, a pool, a downstream.", t=15, d=1),

mcq("d5-06", "systems", "Retry storm",
    "Downstream slows; your 3 layers each retry 3 times. Load on the downstream at worst?",
    ["3×", "9×", "27×", "Unchanged"],
    2, "Retries multiply per layer (3³ = 27). Retry at one layer only, with budgets and backoff, plus a circuit breaker.", t=20, d=2),

decision("d5-07", "systems", "Cache stampede",
    "A hot key (homepage config) expires every 60 s; at expiry 3,000 requests hit the DB at once. Fix?",
    ["Shorter TTL", "Single-flight / request coalescing (one refresher, others serve stale) + early probabilistic refresh",
     "Bigger DB", "Disable the cache"],
    1, "Stale-while-revalidate and a per-key lock (or probabilistic early expiration) collapse N misses into 1 fetch.",
    ["Names stampede/dogpile", "Single-flight or lock", "Serve stale during refresh"], t=60),

mcq("d5-08", "systems", "Cache-aside race",
    "Cache-aside: on write you `UPDATE db` then `SET cache = new`. Two concurrent writers. Risk?",
    ["None", "Cache can end up with the older value if the SETs land out of order; prefer DELETE cache after DB write (+ short TTL)",
     "DB deadlock", "Cache memory blowup"],
    1, "Deleting on write lets the next read repopulate from the source of truth. There's still a smaller race (read of old value repopulating after delete) — TTLs bound it.", t=25, d=2),

decision("d5-09", "systems", "Sync vs async",
    "Order service calls the email service synchronously; when email is slow, checkout fails. What do you propose?",
    ["Add retries to the HTTP call",
     "Publish an OrderPlaced event (outbox → queue); email consumes asynchronously; checkout no longer depends on email availability",
     "Increase the email service's replicas",
     "Put email in the same deployable"],
    1, "Email isn't on the critical path of taking money. Decouple with a durable queue; use an outbox so the event isn't lost if the publish fails after commit.",
    ["Critical path reasoning", "Outbox for atomicity", "Consumer idempotency"], t=60),

decision("d5-10", "opensearch", "New vector DB?",
    "A team wants to add a dedicated vector database alongside your existing OpenSearch k-NN cluster for a new RAG feature (5M chunks). Your call?",
    ["Yes — specialised tools are always better",
     "Default to the existing OpenSearch (ops, security, backups, hybrid search already solved); adopt a new store only if measured requirements (latency, recall, cost, filtering) aren't met — write down those criteria",
     "No — never add new infrastructure",
     "Let each team pick its own"],
    1, "Staff-level answer: cost of a new datastore is operational (on-call, upgrades, security reviews), not just licensing. 5M vectors is well within OpenSearch range. Decide with explicit criteria and a benchmark.",
    ["Considers ops/total cost", "Uses scale numbers", "Explicit adoption criteria", "Benchmark before committing"], t=90, d=3),

short("d5-11", "opensearch", "Embedding model migration plan",
    "Outline how you'd migrate a production OpenSearch index from one embedding model (1024-d) to another (1536-d) with zero downtime and a safe rollback.",
    """
    - New index (new mapping/dimension) behind an alias; the old index keeps serving.
    - Backfill: batch re-embed all docs into the new index (rate-limited, resumable). Dual-write new/updated docs to both indices during the window (or replay a change log after backfill).
    - Evaluate before switching: offline judged set (recall@k / nDCG), then shadow traffic or an A/B on a slice; also latency and cost.
    - Cut over by atomically swapping the alias. Query side must embed with the matching model — version the model with the index.
    - Rollback = swap alias back (keep old index + dual writes for a few days). Then delete old.
    """,
    ["New index + alias", "Backfill + dual-write", "Offline + online evaluation",
     "Query embedding model tied to index version", "Alias swap rollback"], t=180, d=3),

mcq("d5-12", "opensearch", "Reindex without downtime",
    "What makes an index cutover atomic for clients?",
    ["Deleting the old index first", "Pointing clients at an alias and swapping it in one `_aliases` request (remove+add)",
     "Restarting the cluster", "Using _reindex with wait_for_completion"],
    1, "Clients never reference physical index names; the alias action list is applied atomically.", t=15, d=1),

mcq("d5-13", "systems", "Zero-downtime column rename",
    "Rename `users.fullname` → `display_name` with rolling deploys. Right sequence?",
    ["Rename column, deploy code", "Expand/contract: add new column → write both → backfill → read new → stop writing old → drop old",
     "Deploy code that reads both, then rename", "Do it in one migration during low traffic"],
    1, "During a rolling deploy old and new code run together; every step must be compatible with both.", t=25, d=2),

bug("d5-14", "java", "Lost update",
    "Two concurrent `addPoints` calls for the same user sometimes lose one. Click the cause.",
    """
    @Transactional
    public void addPoints(long userId, int pts) {
        User u = userRepo.findById(userId).orElseThrow();
        int current = u.getPoints();
        u.setPoints(current + pts);
        userRepo.save(u);
    }
    """, "java", [[3, 4, 5]],
    "Read-modify-write at READ COMMITTED: both read 100, both write 100+pts. Use an atomic `UPDATE users SET points = points + :pts WHERE id = :id`, `@Version` optimistic locking with retry, or `SELECT ... FOR UPDATE`.", t=40, d=2),

mcq("d5-15", "systems", "Deadlock in Postgres",
    "Transfer A→B locks A then B; transfer B→A locks B then A. Occasional `deadlock detected`. Fix?",
    ["Increase lock_timeout", "Always lock rows in a consistent order (e.g. ascending id), and retry on deadlock errors",
     "Use READ UNCOMMITTED", "Bigger connection pool"],
    1, "Consistent lock ordering removes the cycle. Postgres resolves deadlocks by aborting one tx, so retry logic is still needed.", t=20, d=2),

mcq("d5-16", "systems", "Idempotency keys",
    "Client retries `POST /payments` after a timeout. How do you prevent a double charge?",
    ["Ask clients not to retry", "Client sends an Idempotency-Key; server stores key → result atomically and returns the stored result for repeats",
     "Use PUT instead of POST", "Rate limit the endpoint"],
    1, "The key must be stored in the same transaction as the side effect (or before it, with a state), and conflicting payloads with the same key rejected.", t=20, d=1),

review("d5-17", "review", "MR: search indexer", "search-indexer-contention",
    "Open `drills/search-indexer-contention` MR. Timebox: 15 minutes. Tick what you caught.",
    ["synchronized around network IO (bulk request)",
     "Unbounded executor queue (OOM under backlog)",
     "refresh=true on every write",
     "No real batching: a bulk request per doc (flush on every add)",
     "Bulk builder reused on retry (builders are single-use) / infinite retry loop",
     "Retry without backoff/jitter",
     "Partial bulk failures ignored (errors flag not checked)",
     "Indexing directly into physical index name instead of alias",
     "No metrics around queue depth / failures"],
    "All present. Partial bulk failures are the silent one: `_bulk` returns 200 even when items fail.", t=900, d=3),

decision("d5-18", "systems", "Rolling out a risky change",
    "You're changing the ranking function for all search traffic. How do you ship?",
    ["Merge Friday evening when traffic is low",
     "Behind a flag; offline eval → 1% canary with SLO + relevance guardrails (latency, zero-result rate, CTR) → ramp; instant flag-off rollback",
     "Ship to everyone and watch dashboards",
     "Ask QA to sign off and ship"],
    1, "Decouple deploy from release; ramp with guardrail metrics that would actually catch a regression.",
    ["Feature flag", "Staged ramp", "Guardrail metrics named", "Fast rollback"], t=60),

short("d5-19", "systems", "SLO math",
    "Your SLO is 99.9% availability over 30 days. How much downtime budget is that, and what do you do when 70% is burned in week 1?",
    """
    0.1% of 30 days = 0.001 × 43,200 min = 43.2 minutes.
    70% burned in week 1: freeze risky launches (per error-budget policy), focus on reliability work from the burn's causes, tighten change controls (canaries), and alert on burn *rate* (multi-window) rather than raw errors.
    """,
    ["~43 minutes", "Error budget policy / freeze", "Burn-rate alerting"], t=90),

mcq("d5-20", "java", "Unbounded executor",
    "`Executors.newFixedThreadPool(8)` receives work faster than it processes. What happens eventually?",
    ["Tasks are rejected", "The unbounded LinkedBlockingQueue grows until OOM, with latency rising long before",
     "It adds threads", "It blocks the submitter"],
    1, "Use a `ThreadPoolExecutor` with a bounded queue and a policy (CallerRunsPolicy for backpressure, or reject and shed load).", t=20, d=2),

mcq("d5-21", "systems", "Measuring latency",
    "Your load tool reports p99 = 40 ms, but users see multi-second stalls. A likely measurement flaw?",
    ["Using p99 instead of mean", "Coordinated omission — a closed-loop generator stops sending while the system stalls, so stalls are under-sampled",
     "Too many requests", "Clock skew"],
    1, "Use open-loop / constant-rate load (wrk2, k6 constant-arrival-rate) and HDR histograms.", t=25, d=3),

decision("d5-22", "systems", "Tech debt vs features",
    "PM asks why you want 2 sprints for 'refactoring the indexer'. Best framing?",
    ["It's best practice", "Quantify: incidents/on-call hours it caused, lead time for indexing features, failure rate — and propose scoped milestones with measurable outcomes",
     "Engineers are unhappy", "Do it secretly inside feature work"],
    1, "Translate debt into cost the business already feels, then make it incremental and measurable.",
    ["Numbers from incidents/lead time", "Scoped milestones", "Outcome metric"], t=60),

short("d5-23", "systems", "Reviewing a design doc",
    "A junior's design doc for a new ingestion service lands on your desk. List the five questions you ask first.",
    """
    1. What are the numbers? (throughput, payload size, growth, latency targets)
    2. What happens when each dependency is slow/down? (timeouts, retries, backpressure, DLQ)
    3. Who owns the data and what's the source of truth? (consistency, idempotency, replays)
    4. How do we deploy and roll back, including data/schema changes?
    5. How will we know it's working? (metrics, alerts, SLO, dashboards)
    Bonus: what did you consider and reject, and why? Cost?
    """,
    ["Scale numbers", "Failure modes", "Data ownership/consistency", "Rollout/rollback", "Observability", "Alternatives considered"], t=120),

mcq("d5-24", "systems", "Consistent hashing",
    "Why use consistent hashing for a cache cluster instead of `hash(key) % N`?",
    ["Faster hash function", "Adding/removing a node remaps only ~1/N of keys instead of nearly all",
     "Better security", "Guarantees even load without virtual nodes"],
    1, "With modulo, changing N reshuffles almost everything → cache cold-start storm. Virtual nodes smooth the distribution.", t=15, d=1),

mcq("d5-25", "celery", "Speed recall: which setting?",
    "Celery: long tasks get duplicated on Redis after exactly one hour. Setting?",
    ["task_time_limit", "broker_transport_options visibility_timeout", "result_expires", "worker_prefetch_multiplier"],
    1, "Raise visibility_timeout above the longest task/ETA.", t=10, d=1),

mcq("d5-26", "spring", "Speed recall: proxy rule",
    "@Transactional, @Async, @Cacheable all fail in the same situation. Which?",
    ["On public methods", "When called via `this` from the same class", "On interfaces", "In tests"],
    1, "All proxy-based. Call through another bean.", t=10, d=1),

lab("d5-27", "review", "Full staff loop",
    """Pick the MR you scored worst on this week. Without looking at the key:
    1. Write the review as GitLab comments (severity-tagged: blocker / should / nit).
    2. Write a 5-line summary comment a busy lead would read: what's risky, what must change before merge, what can be a follow-up.
    3. Push a fix for the single worst issue.
    Timebox 25 minutes.""",
    "Compare your comments to the rubric in the original review drill.",
    ["Severity-tagged comments", "Summary for the lead", "Fixed the top issue", "Within 25 minutes"], t=1500, d=3),
]
