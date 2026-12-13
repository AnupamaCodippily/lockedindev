from common import *

DAY = 2
THEME = "Java & Spring under load"

ITEMS = [
mcq("d2-01", "spring", "Self-invocation",
    "`placeOrder()` (no annotation) calls `this.saveAudit()` which is `@Transactional(propagation = REQUIRES_NEW)` in the same bean. What happens?",
    ["saveAudit runs in a new transaction", "saveAudit runs with no transaction-proxy behaviour at all — the annotation is ignored for this call",
     "Spring throws at startup", "It joins the caller's transaction"],
    1, "Spring's @Transactional is proxy-based. `this.x()` bypasses the proxy, so no transaction advice applies. Move the method to another bean, inject self, or use TransactionTemplate.", t=25, d=2),

bug("d2-02", "spring", "Transaction that never rolls back",
    "Payments sometimes save a `Payment` row even when the charge fails. Click the lines responsible.",
    """
    @Service
    public class PaymentService {
        private final PaymentRepo repo;
        private final Gateway gateway;

        @Transactional
        public void pay(Order o) throws GatewayException {
            repo.save(new Payment(o.id(), "PENDING"));
            charge(o);
        }

        @Transactional(propagation = Propagation.REQUIRES_NEW)
        private void charge(Order o) throws GatewayException {
            gateway.charge(o.total());   // throws checked GatewayException
        }
    }
    """, "java", [[6, 7], [12, 13]],
    """7: by default Spring rolls back only on RuntimeException/Error; a checked GatewayException commits the PENDING row. Use `rollbackFor = GatewayException.class` (or a runtime exception). 13: @Transactional on a private method called via `this` is ignored — no new transaction, so the annotation gives false confidence.""", t=75),

mcq("d2-03", "spring", "Default rollback rules",
    "Which exception thrown out of a default `@Transactional` method will NOT roll back?",
    ["IllegalStateException", "DataIntegrityViolationException", "java.io.IOException", "OutOfMemoryError"],
    2, "Checked exceptions commit by default. Unchecked (RuntimeException) and Errors roll back.", t=15, d=1),

mcq("d2-04", "spring", "REQUIRES_NEW under load",
    "Every request does: outer @Transactional → calls another bean's REQUIRES_NEW audit method. Hikari pool = 10. At ~10 concurrent requests the service freezes. Why?",
    ["REQUIRES_NEW is not thread-safe", "Each request holds 1 connection and needs a 2nd for the inner tx; with all 10 held, every thread waits for a connection that never frees",
     "Postgres limits nested transactions", "Hikari's default timeout is infinite"],
    1, "REQUIRES_NEW suspends the outer tx but keeps its connection. N concurrent requests need 2N connections → pool deadlock (until connectionTimeout, default 30s). Size pool > 2× concurrency, or avoid nested tx in the hot path.", t=40, d=3),

bug("d2-05", "java", "Shared mutable state in a singleton",
    "Under load this bean returns wrong dates and occasionally loops forever at 100% CPU. Click the culprits.",
    """
    @Component
    public class ReportCache {
        private final Map<String, Report> cache = new HashMap<>();
        private final SimpleDateFormat fmt = new SimpleDateFormat("yyyy-MM-dd");

        public Report get(String key) {
            Report r = cache.get(key);
            if (r == null) {
                r = build(key);
                cache.put(key, r);
            }
            return r;
        }

        public String label(Date d) {
            return fmt.format(d);
        }
    }
    """, "java", [3, 4],
    """Spring beans are singletons shared by all request threads. 3: unsynchronised HashMap under concurrent writes can corrupt (historically infinite loops on resize) — use ConcurrentHashMap.computeIfAbsent. 4: SimpleDateFormat is not thread-safe — use java.time DateTimeFormatter (immutable). Lines 7–11 are also a check-then-act race, fixed by computeIfAbsent.""", t=60),

mcq("d2-06", "java", "ConcurrentHashMap race",
    "`if (!map.containsKey(k)) map.put(k, expensive(k));` on a ConcurrentHashMap. Problem?",
    ["None — CHM is thread-safe", "Check-then-act race: two threads can both compute and put; use `computeIfAbsent`",
     "containsKey is O(n)", "put throws on duplicate"],
    1, "Each call is atomic, the combination isn't. `computeIfAbsent` runs the function atomically per key (keep it short — it blocks that bin).", t=20, d=1),

mcq("d2-07", "spring", "N+1",
    "Endpoint lists 50 orders and their lazy `items`. SQL log shows 51 queries. Best fix for this endpoint?",
    ["Switch items to EAGER globally", "A `JOIN FETCH`/`@EntityGraph` query for this use case (or `@BatchSize`)",
     "Add a second-level cache", "Increase the connection pool"],
    1, "Fetch strategy per use case. Global EAGER causes over-fetching everywhere else. Note: JOIN FETCH + pagination on collections paginates in memory — use batch size or a two-step id query for paged lists.", t=25, d=2),

short("d2-08", "spring", "Threads stuck on Hikari",
    "A thread dump shows 200 Tomcat threads WAITING in `HikariPool.getConnection`. Pool size is 10. CPU is 5%. What's your diagnosis path and likely fix?",
    """
    Symptom = connection starvation: low CPU, high latency, threads parked on the pool.
    Likely cause: connections held too long — usually a remote HTTP call or slow work inside a @Transactional method, or leaked connections, or N+1 inflating hold time.
    Steps: (1) Hikari metrics: active/idle/pending, usage time; (2) enable `leakDetectionThreshold`; (3) find what the 10 threads *holding* connections are doing in the same dump (that's the real culprit, not the 190 waiters); (4) DB side: pg_stat_activity for long-running/idle-in-transaction.
    Fixes: move remote calls out of the transaction, add timeouts to them, shorten transactions, then size the pool from measurements (not just bigger). Set `connectionTimeout` low enough to fail fast.
    """,
    ["Names it pool starvation, not CPU", "Looks at the threads HOLDING connections",
     "Remote call / long work inside tx as prime suspect", "Leak detection / pg_stat_activity",
     "Fix by shortening hold time before resizing pool"], t=150, d=3),

mcq("d2-09", "java", "volatile",
    "`private volatile int count; void inc(){ count++; }` called from 8 threads. Result after 1,000 calls each?",
    ["Exactly 8,000", "≤ 8,000 — volatile gives visibility, not atomic read-modify-write",
     "Deadlock", "Compile error"],
    1, "`count++` is read, add, write. Use AtomicInteger/LongAdder or a lock.", t=20, d=1),

bug("d2-10", "java", "Broken double-checked locking",
    "Click the line that makes this lazy singleton unsafe.",
    """
    public class Client {
        private static Client instance;

        public static Client get() {
            if (instance == null) {
                synchronized (Client.class) {
                    if (instance == null) {
                        instance = new Client();
                    }
                }
            }
            return instance;
        }
    }
    """, "java", [2],
    "Without `volatile`, another thread can see a non-null reference to a partially constructed object (reordering). Mark it volatile, or use the holder-class idiom / an enum.", t=40),

decision("d2-11", "java", "Virtual threads",
    "Your Spring Boot 3 service (Java 21) is IO-bound: each request calls 3 HTTP services and Postgres. You're considering `spring.threads.virtual.enabled=true`. Best plan?",
    ["Enable it and raise Hikari to 2,000 connections to match",
     "Enable it, keep the DB pool bounded (it becomes your real limiter), check for pinning (synchronized around blocking IO on JDK 21–23) and add timeouts",
     "Don't — virtual threads are only for CPU-bound work",
     "Use them only via CompletableFuture.supplyAsync"],
    1, "Virtual threads make blocking cheap but don't create DB capacity; the pool/semaphore must still bound concurrency to downstreams. On JDK 21–23 blocking inside `synchronized` pins the carrier thread (fixed in JDK 24 via JEP 491); ReentrantLock avoids it.",
    ["Downstream limits still apply", "Knows pinning caveat", "Measure before/after"], t=90, d=3),

mcq("d2-12", "java", "supplyAsync default executor",
    "`CompletableFuture.supplyAsync(() -> httpClient.call())` with no executor argument, at 500 rps. Risk?",
    ["None", "It runs on ForkJoinPool.commonPool (≈ cores−1 threads); blocking IO there starves every other user of the common pool, incl. parallel streams",
     "It creates a new thread per call", "It runs on the caller thread"],
    1, "Always pass a dedicated, bounded executor for blocking work.", t=25, d=2),

mcq("d2-13", "spring", "Prototype in singleton",
    "A `@Scope(\"prototype\")` bean is `@Autowired` into a singleton controller. How many instances does the controller ever use?",
    ["One per request", "One — injected once at construction", "One per thread", "Spring refuses to inject it"],
    1, "Injection happens once. Use `ObjectProvider<T>.getObject()`, lookup methods, or a scoped proxy for a fresh instance per use.", t=20, d=2),

mcq("d2-14", "spring", "@Async not async",
    "`@EnableAsync` is on. `sendEmail()` is `@Async`. `register()` in the same class calls `sendEmail()`, but it still runs synchronously. Why?",
    ["@Async needs a return type of Future", "Self-invocation bypasses the proxy, same as @Transactional",
     "The default executor is synchronous", "@Async only works on interfaces"],
    1, "Proxy-based AOP again. Move it to another bean. Also define a bounded TaskExecutor — don't rely on defaults.", t=15, d=1),

config("d2-15", "spring", "HTTP client with timeouts",
    "Write a Spring `RestClient` (or RestTemplate) bean for the payments API with: 2s connect timeout, 5s read timeout, base URL from config. From memory.",
    """
    @Configuration
    class PaymentsClientConfig {
      @Bean
      RestClient paymentsClient(@Value("${payments.base-url}") String baseUrl) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(2));
        factory.setReadTimeout(Duration.ofSeconds(5));
        return RestClient.builder()
            .baseUrl(baseUrl)
            .requestFactory(factory)
            .build();
      }
    }
    """,
    ["Connect timeout set", "Read timeout set", "Base URL externalised",
     "Single shared bean (not new client per call)", "Bonus: pooled factory (JDK HttpClient/Apache) for production"], t=240),

mcq("d2-16", "java", "Mutable key in HashSet",
    "You add a `User` to a HashSet, then change `user.email` (used in hashCode). `set.contains(user)` returns?",
    ["true", "false (most likely) — it's in the bucket for the old hash", "Throws ConcurrentModificationException", "Depends on equals only"],
    1, "Hash-based collections assume keys' hashCode doesn't change while stored. Use immutable keys (records) or don't mutate.", t=20, d=1),

bug("d2-17", "java", "Swallowed interrupt + leak",
    "Click the problem lines.",
    """
    public String fetchWithRetry(URL url) {
        for (int i = 0; i < 3; i++) {
            try {
                InputStream in = url.openStream();
                return new String(in.readAllBytes());
            } catch (IOException e) {
                try {
                    Thread.sleep(1000);
                } catch (InterruptedException ie) {
                    // ignore
                }
            }
        }
        return null;
    }
    """, "java", [4, [9, 10]],
    """4: stream never closed (and leaks on exceptions) — use try-with-resources. 10: swallowing InterruptedException hides shutdown/cancel requests; call `Thread.currentThread().interrupt()` and stop retrying. Also: fixed 1s retry with no jitter, and `return null` instead of throwing.""", t=60),

mcq("d2-18", "java", "Handling InterruptedException",
    "Inside a worker loop you catch InterruptedException. Correct handling when you can't rethrow?",
    ["Log and continue", "Restore the flag with `Thread.currentThread().interrupt()` and exit the loop",
     "Call `Thread.interrupted()`", "Wrap in RuntimeException and continue"],
    1, "Interrupts are how executors cancel work. Swallowing them makes shutdown hang.", t=15, d=1),

short("d2-19", "java", "GC latency spikes",
    "A Java 21 service on G1 shows p99 spikes every ~5 minutes; old gen sits at ~90% after each GC. What do you check and what are the likely fixes?",
    """
    Old gen staying ~90% after collection → live set is close to heap size: either heap too small or a leak/unbounded cache.
    Check: GC logs (`-Xlog:gc*`) for mixed/full GC and pause times; trend of post-GC occupancy (rising = leak); allocation rate; heap histogram/dump (`jcmd GC.class_histogram`, `GC.heap_dump`) for the dominating retainers (caches, maps, session state).
    Fixes: bound caches (Caffeine with size/TTL), fix the leak, right-size heap (MaxRAMPercentage), consider Generational ZGC for low-pause needs. Don't start with flag tweaking.
    """,
    ["Post-GC occupancy as key signal", "GC logs + histogram/heap dump",
     "Leak vs undersized heap", "Bounded caches", "Knows ZGC as low-pause option"], t=150, d=3),

decision("d2-20", "systems", "Inventory decrement under contention",
    "Flash sale: 5,000 rps trying to decrement stock on ~20 hot SKUs. Current code: read row → check stock → update (JPA). Overselling happens. Pick the approach.",
    ["`synchronized` on the service method",
     "Single atomic statement: `UPDATE stock SET qty = qty - :n WHERE sku = :sku AND qty >= :n` and check rows affected",
     "Optimistic locking with @Version and unlimited retries",
     "SERIALIZABLE isolation for all transactions"],
    1, "One conditional UPDATE is atomic in the DB and holds the row lock for microseconds. synchronized fails with >1 instance; @Version on a hot row turns into a retry storm; SERIALIZABLE everywhere throttles everything.",
    ["Atomic conditional update", "Checks affected rows", "Explains why @Version thrashes on hot rows",
     "Notes synchronized is per-JVM"], t=90, d=3),

mcq("d2-21", "spring", "OptimisticLockException",
    "An entity has `@Version`. Two users save edits from the same version. What happens to the second save?",
    ["Silently overwrites", "Throws ObjectOptimisticLockingFailureException; you retry with fresh state or report a conflict",
     "Blocks until the first commits", "Merges fields"],
    1, "That's the point of @Version: lost-update detection without holding locks. Retry only if the operation is safe to recompute.", t=15, d=1),

review("d2-22", "review", "MR: order-service", "spring-order-service",
    "Open `drills/spring-order-service` MR in GitLab. Review it like a senior on your team. Then tick what you caught.",
    ["@Transactional on private/self-invoked method",
     "Remote HTTP call inside a DB transaction",
     "No timeout on the HTTP client",
     "N+1 lazy loading in a loop",
     "HashMap cache in a singleton bean (thread-safety)",
     "Exception swallowed / logged and ignored",
     "Checked exception without rollbackFor",
     "Read-modify-write stock update (lost update)"],
    "Each of these is in the diff. The remote call inside the transaction combined with no timeout is the outage-maker: one slow dependency drains the connection pool.", t=900),

mcq("d2-23", "spring", "Liveness vs readiness in Actuator",
    "During startup, the app loads a 2-minute cache warmup. Which probe should fail during warmup?",
    ["Liveness", "Readiness", "Both", "Neither"],
    1, "Readiness keeps traffic away until warm; failing liveness would kill and restart it forever. (Or use a startup probe.)", t=15, d=1),

mcq("d2-24", "java", "Records",
    "Which is true of a Java `record`?",
    ["Fields are mutable by default", "Gets equals/hashCode/toString from its components and fields are final",
     "Can extend another class", "Cannot have methods"],
    1, "Records are shallowly immutable carriers — great as map keys and DTOs. A record holding a List is still mutable through that list.", t=15, d=1),

mcq("d2-25", "java", "parallel() on a server",
    "A controller does `items.parallelStream().map(this::callApi)`. What's wrong?",
    ["Nothing", "Blocking IO on the shared common pool — all requests contend for ~cores threads",
     "parallelStream isn't ordered", "It's slower than sequential always"],
    1, "Parallel streams are for CPU-bound work on large data. For fan-out IO, use a bounded executor or virtual threads.", t=20, d=2),

short("d2-26", "java", "Who holds the lock?",
    "Production Java service: requests hang; you suspect a lock. How do you find which code holds it and who's waiting?",
    """
    Take 2–3 thread dumps a few seconds apart: `jcmd <pid> Thread.print` (or jstack / `kill -3`).
    Look for threads `BLOCKED (on object monitor)` with `- waiting to lock <0x...>`, then search the same address for `- locked <0x...>` — that thread is the holder; read its stack to see what it's doing (often IO under a lock). `j.u.c` locks show as `parking to wait for <0x...>` with owner info under "Locked ownable synchronizers".
    JVM reports deadlocks automatically at the end of the dump. For continuous view: JFR (`jdk.JavaMonitorEnter`) or async-profiler `-e lock`.
    """,
    ["Multiple thread dumps", "Matches 'waiting to lock' to 'locked' address",
     "Reads the holder's stack", "Knows JFR/async-profiler lock profiling"], t=120, d=3),
]
