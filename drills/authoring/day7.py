from common import *

DAY = 7
THEME = "Java concurrency and Spring in anger"

ITEMS = [
mcq("d7-01", "java", "equals without hashCode",
    "A class overrides `equals` but not `hashCode`. You add an instance to a HashSet, then call `contains` with an equal but distinct instance. Result?",
    ["Always true", "Usually false", "Compile error", "Throws at runtime"],
    1, "The two objects almost certainly have different identity hash codes, so lookup never reaches `equals`. Equal objects must have equal hash codes.", t=15, d=1),

mcq("d7-02", "java", "Boxed comparison",
    "What does this print?",
    ["true true", "true false", "false false", "false true"],
    1, "`Integer.valueOf` caches -128 to 127, so the first pair is the same object and the second (by default) isn't. Compare boxed values with `equals`.", t=15, d=1,
    code="""
    Integer a = 127, b = 127;
    Integer c = 128, d = 128;
    System.out.println((a == b) + " " + (c == d));
    """, lang="java"),

mcq("d7-03", "java", "orElse vs orElseGet",
    "`cache.find(id).orElse(loadFromDb(id))` hits the database even on a cache hit. Why?",
    ["Optional is lazy and re-evaluates on access", "Arguments are evaluated before orElse is called",
     "find() returns an empty Optional the first time", "orElse always prefers the fallback when it is non-null"],
    1, "Java evaluates method arguments eagerly. Use `orElseGet(() -> loadFromDb(id))`.", t=15, d=1),

mcq("d7-04", "java", "The silent CompletableFuture",
    "`CompletableFuture.runAsync(this::sync)` throws inside `sync`. Nothing is logged. Why?",
    ["runAsync retries failures quietly", "The exception is stored in a future nobody inspects",
     "The common pool discards unchecked exceptions by design", "Async exceptions go to System.err, which is off in prod"],
    1, "The failure only surfaces through `join`, `get`, `whenComplete`, `exceptionally` and so on. Always attach a handler to fire-and-forget futures. The same applies to `ExecutorService.submit`.", t=20, d=2),

mcq("d7-05", "java", "ThreadLocal in a pool",
    "Tenant ID is kept in a ThreadLocal and set at the start of each request. Occasionally a request sees another tenant's ID. Cause?",
    ["ThreadLocal isn't visible across CPU cores", "A pooled thread kept the value from an earlier request",
     "Two requests share one thread at the same time", "The garbage collector cleared the entry mid-request"],
    1, "Servlet threads are reused. If a code path skips setting the value, it reads the previous one. Clear it with `remove()` in a `finally` block, normally in a filter.", t=20, d=2),

mcq("d7-06", "java", "Money arithmetic",
    "Which comparison is true?",
    ["new BigDecimal(\"2.0\").equals(new BigDecimal(\"2.00\"))", "new BigDecimal(\"2.0\").compareTo(new BigDecimal(\"2.00\")) == 0",
     "new BigDecimal(0.1).equals(new BigDecimal(\"0.1\"))", "0.1 + 0.2 == 0.3"],
    1, "`equals` also compares scale, so 2.0 and 2.00 differ. `new BigDecimal(0.1)` captures the binary double error. Build from strings or `valueOf`, and compare with `compareTo`.", t=25, d=2),

mcq("d7-07", "java", "Lock discipline",
    "Where does `lock.unlock()` belong when using ReentrantLock?",
    ["As the last statement of the try block", "In a finally block, with lock() called just before try",
     "Nowhere: it auto-releases when the variable leaves scope", "In a finally block, with lock() as the first line inside try"],
    1, "If `lock()` sits inside the try and fails, the finally block calls `unlock()` on a lock you don't hold and throws IllegalMonitorStateException, masking the real error.", t=20, d=2),

mcq("d7-08", "java", "CallerRunsPolicy",
    "A ThreadPoolExecutor with a bounded queue uses CallerRunsPolicy. What happens when the queue is full?",
    ["The oldest queued task is dropped", "The submitting thread runs the task itself",
     "submit() blocks until a slot frees up", "A RejectedExecutionException is thrown"],
    1, "That slows the producer, giving simple backpressure. Be careful when the caller is an event loop or a request thread with a tight deadline.", t=20, d=2),

mcq("d7-09", "java", "Suppressed exceptions",
    "In try-with-resources, both the body and `close()` throw. What does the caller see?",
    ["The close() exception only", "The body's exception, with close()'s attached as suppressed",
     "Whichever was thrown last", "A new exception that wraps both of them as causes"],
    1, "Read them with `getSuppressed()`. With a hand-written finally, the close failure would replace the original error.", t=20, d=2),

mcq("d7-10", "spring", "Open Session in View",
    "Spring Boot's default `spring.jpa.open-in-view=true` has which production cost?",
    ["Entities are cached across different users' requests", "A DB connection can be held while the response is rendered",
     "Every request opens a read-write transaction", "Lazy associations are always loaded eagerly"],
    1, "The persistence context stays open for the whole web request, and once used, its connection typically isn't released until the end. It also hides N+1 queries in serialisation. Turn it off and fetch what you need in the service.", t=30, d=3),

mcq("d7-11", "spring", "Paging a fetch join",
    "Hibernate warns that `firstResult/maxResults` is specified with a collection fetch and is applied in memory. What does that mean?",
    ["Page numbers will be off by one", "All matching rows are loaded, then paged in the JVM",
     "The collection is silently truncated on each page", "The second-level cache is serving stale pages"],
    1, "A join multiplies rows, so SQL LIMIT can't page parents correctly. Page the parent IDs first, then fetch the children with `IN (:ids)`, or use `@BatchSize`.", t=30, d=3),

mcq("d7-12", "spring", "Send email after commit",
    "You publish an event inside a transaction and must email the customer only if the order commits. Which listener?",
    ["@EventListener", "@TransactionalEventListener", "@Async @EventListener", "@EventListener with @Transactional(REQUIRES_NEW)"],
    1, "Its default phase is AFTER_COMMIT. A plain `@EventListener` runs right away, before the outcome is known. If the process dies after commit the email is lost, so use an outbox when that matters.", t=20, d=2),

mcq("d7-13", "spring", "Validation that never runs",
    "The DTO has `@NotBlank` and `@Min` on its fields, yet bad input reaches the service. What's missing on the `@RequestBody` parameter?",
    ["@NonNull", "@Valid", "@ModelAttribute", "@Constraint"],
    1, "Constraints are only checked when validation is triggered with `@Valid` or `@Validated`. Nested objects need `@Valid` on the field too.", t=12, d=1),

mcq("d7-14", "spring", "@Cacheable does nothing",
    "Caching is enabled, but a `@Cacheable` method runs every time when called from another method of the same class. Why?",
    ["The cache key defaults to the thread name", "The call doesn't go through the Spring proxy",
     "Return values must be Serializable to be cached", "@Cacheable only applies to repository beans"],
    1, "It's the same proxy rule as `@Transactional` and `@Async`: `this.method()` bypasses the advice.", t=15, d=1),

mcq("d7-15", "spring", "When disabling CSRF is fine",
    "For which API is turning off Spring Security's CSRF protection reasonable?",
    ["A server-rendered app with session cookies", "One that only accepts a Bearer token in the Authorization header",
     "Any API that returns JSON rather than HTML", "One whose session cookie is marked HttpOnly and Secure"],
    1, "CSRF works because browsers attach cookies automatically. A header token isn't sent that way. HttpOnly stops scripts reading the cookie; it doesn't stop the browser sending it.", t=30, d=2),

bug("d7-16", "java", "Bounded buffer",
    "Under load this queue occasionally hands out null or hangs. Click the lines responsible.",
    """
    public class Buffer<T> {
        private final Deque<T> items = new ArrayDeque<>();
        private final int cap = 100;

        public synchronized void put(T t) throws InterruptedException {
            while (items.size() == cap) wait();
            items.addLast(t);
            notify();
        }

        public synchronized T take() throws InterruptedException {
            if (items.isEmpty()) wait();
            T t = items.pollFirst();
            notify();
            return t;
        }
    }
    """, "java", ["if (items.isEmpty()) wait()", [8, 14]],
    """The `if` must be `while`: a thread can wake spuriously, or find another consumer already took the item, and then return null. `notify()` wakes one arbitrary waiter; with producers and consumers on the same monitor it can wake the wrong kind and everyone sleeps. Use `notifyAll()`, or just use `ArrayBlockingQueue`.""", t=75, d=3),

bug("d7-17", "spring", "User endpoint",
    "Click the lines you'd block this controller on.",
    """
    @RestController
    @RequestMapping("/users")
    public class UserController {
        @Autowired EntityManager em;
        @Autowired UserRepository users;

        @GetMapping("/search")
        public List<User> search(@RequestParam String name) {
            return em.createNativeQuery(
                "SELECT * FROM users WHERE name LIKE '%" + name + "%'", User.class)
                .getResultList();
        }

        @PutMapping("/{id}")
        public User update(@PathVariable Long id, @RequestBody User body) {
            body.setId(id);
            return users.save(body);
        }

        @ExceptionHandler(Exception.class)
        public ResponseEntity<String> oops(Exception e) {
            return ResponseEntity.ok(ExceptionUtils.getStackTrace(e));
        }
    }
    """, "java", ["LIKE '%\"", ["@RequestBody User body", "body.setId(id)", "users.save(body)"], "ResponseEntity.ok("],
    """String concatenation is SQL injection: bind a parameter. Binding the request straight to the entity is mass assignment (a client can set `role` or `passwordHash`), with no ownership check on `id`: use a DTO. The handler returns 200 for errors and leaks stack traces. Returning `User` entities also exposes every column.""", t=75, d=2),

bug("d7-18", "java", "Parallel fan-out",
    "This should call five services in parallel with a deadline. Click the lines that break that.",
    """
    public List<Quote> quotes(List<Supplier<Quote>> calls) {
        ExecutorService pool = Executors.newFixedThreadPool(5);
        List<Quote> out = new ArrayList<>();
        calls.stream()
             .map(c -> CompletableFuture.supplyAsync(c, pool))
             .map(CompletableFuture::join)
             .forEach(out::add);
        return out;
    }
    """, "java", ["newFixedThreadPool(5)", "CompletableFuture::join"],
    """Creating a pool per call and never shutting it down leaks five threads each time: share one bounded pool. Streams are lazy and process one element at a time, so each call is started and joined before the next starts. Collect the futures to a list first, then join, and add `orTimeout`.""", t=60, d=3),

bug("d7-19", "spring", "Entity with Lombok",
    "This entity causes StackOverflowErrors, surprise queries, and items vanishing from HashSets. Click the lines responsible.",
    """
    @Entity
    @Data
    public class Order {
        @Id
        @GeneratedValue
        private Long id;

        @ManyToOne(fetch = FetchType.EAGER)
        private Customer customer;

        @OneToMany(mappedBy = "order")
        private Set<OrderLine> lines = new HashSet<>();

        @Enumerated(EnumType.STRING)
        private Status status;
    }
    """, "java", ["@Data", "FetchType.EAGER"],
    """`@Data` generates equals, hashCode and toString over every field: bidirectional links recurse, lazy collections load when logged, and the hash changes once the id is assigned. Use `@Getter/@Setter` and an id- or business-key-based equals. `EAGER` on `@ManyToOne` (the JPA default) adds a query or join everywhere you load an order.""", t=50, d=2),

bug("d7-20", "java", "Read-write lock cache",
    "Under load, all threads hang in `get`. Click the line that causes the hang.",
    """
    private final ReentrantReadWriteLock rw = new ReentrantReadWriteLock();
    private final Map<String, String> map = new HashMap<>();

    String get(String k) {
        rw.readLock().lock();
        try {
            String v = map.get(k);
            if (v == null) {
                rw.writeLock().lock();
                try {
                    v = map.computeIfAbsent(k, this::load);
                } finally {
                    rw.writeLock().unlock();
                }
            }
            return v;
        } finally {
            rw.readLock().unlock();
        }
    }
    """, "java", ["rw.writeLock().lock()"],
    """ReentrantReadWriteLock can't upgrade: the writer waits for all read locks to be released, including its own, so the thread deadlocks with itself. Release the read lock, take the write lock, then re-check. Or use `ConcurrentHashMap.computeIfAbsent`.""", t=45, d=3),

decision("d7-21", "java", "Local cache or Redis?",
    "Product data is read 5k times/s across 12 instances and changes hourly. Being 60 seconds stale is fine. The dataset is 20 MB. Which cache?",
    ["Redis, so that every instance sees the same value", "In-process Caffeine with a 60s TTL",
     "Hibernate second-level cache backed by Hazelcast", "None: add read replicas to the database"],
    1, "It's small, read-heavy and tolerates staleness, so in-process gives nanosecond reads with no network dependency. Redis is worth it when data is too big for the heap, must be consistent across instances, or is costly to warm per instance.",
    ["Uses the staleness tolerance", "Size fits in the heap", "No new network dependency", "States when Redis would win", "Mentions TTL jitter or refresh-ahead"], t=60),

decision("d7-22", "spring", "Save and publish",
    "An order service must save to Postgres and publish `OrderPlaced` to a broker. Neither may be lost. Which approach?",
    ["Publish first, then save in the same method", "Write the event to an outbox table in the same transaction",
     "Save, then publish, with three retries on failure", "Use @Transactional across the database and the broker"],
    1, "One local transaction makes both writes atomic. A relay (poller or CDC) then publishes at least once, so consumers must dedupe. Retries don't help if the process dies between the two steps.",
    ["Names the dual-write problem", "Relay or CDC", "At-least-once, so idempotent consumers", "Outbox clean-up and lag monitoring"], t=75, d=3),

decision("d7-23", "spring", "Seat booking locks",
    "Seat booking: many users fight over the same few seats at on-sale time. Each booking is a short single-row update. Which concurrency control?",
    ["Optimistic @Version with automatic retries", "One conditional UPDATE, checking the affected row count",
     "SERIALIZABLE isolation for the whole service", "A Redis distributed lock held for each seat"],
    1, "`UPDATE seats SET holder=? WHERE id=? AND holder IS NULL` is atomic, holds the row lock briefly, and tells losers straight away. Optimistic locking suits low contention; here most attempts would read, compute and fail.",
    ["Recognises high contention", "Atomic conditional write", "Clear answer to the loser", "Hold expiry for abandoned bookings"], t=60),

short("d7-24", "java", "Heap leak hunt",
    "Old-gen usage climbs over two days until OutOfMemoryError. Describe how you find the leak on a production service.",
    """
    1. Confirm: heap after full GC keeps rising (GC logs/metrics). Rising only between GCs isn't a leak.
    2. Capture: `-XX:+HeapDumpOnOutOfMemoryError` with a path on a volume; or `jcmd <pid> GC.heap_dump` on one instance taken out of rotation (it pauses the JVM).
    3. Cheap first look: `jcmd <pid> GC.class_histogram` twice, hours apart, and compare counts.
    4. In Eclipse MAT: dominator tree, largest retained size, then path to GC roots excluding weak references.
    5. Usual suspects: unbounded static maps or caches, ThreadLocals in pools, listeners never removed, unbounded executor queues.
    6. Fix, then prove it: post-GC heap stays flat under a soak test.
    """,
    ["Looks at heap after GC", "Heap dump with its pause risk managed", "Compares histograms", "Dominator tree / path to GC roots",
     "Names two or more usual suspects", "Verifies with a soak"], t=180, d=3),

short("d7-25", "java", "Read the thread dump",
    """What does this show, and what do you change?

    ```
    "http-1" waiting to lock <0x0a> (Account) held by "http-2"
       at Transfer.run(Transfer.java:21)   - locked <0x0b> (Account)
    "http-2" waiting to lock <0x0b> (Account) held by "http-1"
       at Transfer.run(Transfer.java:21)   - locked <0x0a> (Account)
    ```""",
    """
    A lock-ordering deadlock: two transfers in opposite directions (A to B, B to A) each hold one account and want the other. Neither can proceed; only a restart frees them.
    Fix: always lock in a global order, for example the lower account id first. Alternatives: `tryLock` with a timeout and back off, or move the exclusion to the database (`SELECT ... FOR UPDATE ORDER BY id`).
    With several instances, JVM locks don't protect the balance anyway, so the database is the right place.
    Detect: `jstack` or `jcmd Thread.print` reports "Found one Java-level deadlock"; alert on `ThreadMXBean.findDeadlockedThreads()`.
    """,
    ["Names deadlock from lock ordering", "Opposite-direction transfers", "Consistent lock order", "tryLock/timeout or DB lock as alternative",
     "JVM locks don't work across instances"], t=120),

config("d7-26", "spring", "Production application.yml",
    "Write the `application.yml` parts you'd insist on for a JPA web service with 10 pods and a Postgres limit of 200 connections: pool, JPA, shutdown, timeouts and health.",
    """
    server:
      shutdown: graceful
    spring:
      lifecycle:
        timeout-per-shutdown-phase: 25s
      datasource:
        url: ${DB_URL}
        username: ${DB_USER}
        password: ${DB_PASSWORD}
        hikari:
          maximum-pool-size: 15        # 10 pods x 15 = 150, leaves room for deploy surge and admins
          connection-timeout: 2000     # fail fast instead of the 30s default
          max-lifetime: 1500000        # below any LB or DB idle cut-off
          leak-detection-threshold: 20000
      jpa:
        open-in-view: false
        hibernate:
          ddl-auto: validate
        properties:
          jakarta.persistence.query.timeout: 5000
    management:
      endpoint:
        health:
          probes: { enabled: true }
      endpoints:
        web:
          exposure: { include: "health,prometheus" }
    """,
    ["Pool size x pods stays under 200, including rollout surge", "Short connection-timeout", "open-in-view: false", "ddl-auto validate or none",
     "Graceful shutdown with a timeout", "Credentials from the environment", "Only needed actuator endpoints exposed"], t=300),

review("d7-27", "review", "MR: account API", "spring-account-api",
    "Open the `drills/spring-account-api` MR. It adds profile and password endpoints. Review it with security in mind.",
    ["Any user can read or edit another account by ID (no ownership check)",
     "Request bound to the entity, so a client can set `role`",
     "SQL injection in search",
     "Password hashed with unsalted MD5",
     "Password or reset token written to the log",
     "Reset token from java.util.Random and never expires",
     "Security config permits all of /accounts/**",
     "Entity returned in the response, including passwordHash"],
    "All present. The security config makes every other hole reachable without logging in. Ownership checks are the one automated scanners usually miss.", t=900),

review("d7-28", "review", "MR: rate limiter", "java-rate-limiter",
    "Open the `drills/java-rate-limiter` MR. This filter will sit in front of every request on 8 instances. Focus on concurrency and correctness.",
    ["Check-then-act race on the counter (get, compare, put)",
     "Plain HashMap mutated by many threads",
     "Map grows forever: one entry per client, never evicted",
     "Window reset is racy: several threads reset at once, iterating a map others are changing",
     "Limit is per instance, so the real limit is 8x",
     "Client identity taken from a spoofable X-Forwarded-For header",
     "Fixed window allows a double burst at the boundary",
     "Returns 500 (thrown exception) instead of 429 with Retry-After",
     "Thread.sleep in the test makes it slow and flaky"],
    "All present. The header trust is a full bypass: change the header on each request and you're never limited. The unbounded map turns the same trick into an out-of-memory attack.", t=900),
]
