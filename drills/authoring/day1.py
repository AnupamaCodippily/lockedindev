from common import *

DAY = 1
THEME = "Containers, Git and the review loop"

ITEMS = [
mcq("d1-01", "docker", "Layer cache order",
    """A Python service's Dockerfile does `COPY . .` then `RUN pip install -r requirements.txt`. Every one-line code change triggers a 3-minute pip install in CI. Fastest fix?""",
    ["Add `--no-cache-dir` to pip",
     "COPY requirements.txt first, run pip install, then COPY the rest",
     "Switch the base image to alpine",
     "Use ADD instead of COPY"],
    1, """Any change to a COPYed file invalidates that layer and every layer after it. Copy the dependency manifest alone, install, then copy source, so code edits reuse the cached install layer.""", t=20, d=1),

bug("d1-02", "docker", "Spot the Dockerfile problems",
    "Click every line that is a real problem for a production image (not style).",
    """
    FROM python:latest
    WORKDIR /app
    COPY . .
    RUN pip install -r requirements.txt
    ENV AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG
    EXPOSE 8000
    CMD python -m uvicorn app.main:app --host 0.0.0.0
    """, "dockerfile", [1, 3, 5, 7],
    """1: `latest` is unpinned, builds are not reproducible. 3: copying everything before install kills the cache (and may ship .git/.env without a .dockerignore). 5: secrets baked into a layer are readable by anyone with the image. 7: shell-form CMD makes `/bin/sh -c` PID 1, which doesn't forward SIGTERM, so shutdown waits for the 10 s SIGKILL. Also runs as root (no USER) — acceptable to flag too.""", t=60),

mcq("d1-03", "docker", "Why does `docker stop` take 10 seconds?",
    "`docker stop api` always hangs ~10s before the container exits. The Dockerfile uses `CMD java -jar app.jar`. Most likely cause?",
    ["The JVM ignores SIGTERM by design",
     "Shell-form CMD: sh is PID 1 and doesn't forward SIGTERM, so Docker SIGKILLs after the grace period",
     "Docker's default stop signal is SIGINT",
     "The healthcheck interval is 10s"],
    1, "Use exec form `CMD [\"java\",\"-jar\",\"app.jar\"]` (or `exec` in an entrypoint script, or `--init`/tini) so the app itself is PID 1 and receives SIGTERM.", t=25),

mcq("d1-04", "docker", "depends_on readiness",
    "In compose, `api` has `depends_on: [db]`. api crashes on boot with 'connection refused' to Postgres about half the time. Minimal correct fix?",
    ["Add `restart: always` to db",
     "Give db a healthcheck and use `depends_on: { db: { condition: service_healthy } }`",
     "Add `links: [db]`",
     "Put both services on `network_mode: host`"],
    1, "Plain `depends_on` only orders container *start*, not readiness. A healthcheck plus `condition: service_healthy` waits for Postgres to accept connections. (The app should still retry on boot — belt and braces.)", t=25),

config("d1-05", "docker", "Multi-stage Spring Boot image (timed)",
    """Write a Dockerfile for a Maven Spring Boot app that: builds in a JDK stage, runs on a JRE-only image, runs as a non-root user, keeps dependency download cached across source edits, and respects the container memory limit. Write it from memory, then compare.""",
    """
    # syntax=docker/dockerfile:1
    FROM eclipse-temurin:21-jdk AS build
    WORKDIR /src
    COPY mvnw pom.xml ./
    COPY .mvn .mvn
    RUN --mount=type=cache,target=/root/.m2 ./mvnw -q dependency:go-offline
    COPY src src
    RUN --mount=type=cache,target=/root/.m2 ./mvnw -q -DskipTests package

    FROM eclipse-temurin:21-jre
    RUN useradd --system --uid 10001 app
    WORKDIR /app
    COPY --from=build /src/target/*.jar app.jar
    USER 10001
    EXPOSE 8080
    ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75 -XX:+ExitOnOutOfMemoryError"
    ENTRYPOINT ["java","-jar","/app/app.jar"]
    """,
    ["Two stages: JDK build, JRE (or distroless) runtime",
     "pom.xml copied and deps resolved before `COPY src`",
     "Base image tag pinned (not `latest`)",
     "Non-root USER in the runtime stage",
     "Exec-form ENTRYPOINT/CMD",
     "Heap sized relative to container (MaxRAMPercentage), not a hard-coded -Xmx guess",
     "Bonus: BuildKit cache mount for ~/.m2"], t=360),

mcq("d1-06", "docker", "ENTRYPOINT vs CMD",
    "Image has `ENTRYPOINT [\"python\",\"worker.py\"]` and `CMD [\"--queue\",\"default\"]`. What does `docker run img --queue high` execute?",
    ["python worker.py --queue default --queue high",
     "python worker.py --queue high",
     "--queue high (ENTRYPOINT is replaced)",
     "An error: CMD can't be overridden when ENTRYPOINT is set"],
    1, "Run args replace CMD; ENTRYPOINT stays. CMD acts as default args. Override ENTRYPOINT only with `--entrypoint`.", t=20),

short("d1-07", "docker", "Exit code 137",
    "A Java container restarts every ~40 minutes with exit code 137. Explain what 137 means and list your diagnosis steps, in order.",
    """
    137 = 128 + 9 → killed by SIGKILL. In containers that is almost always the kernel OOM killer (cgroup memory limit), or `docker stop` escalation.
    1. `docker inspect -f '{{.State.OOMKilled}}' <c>` (k8s: `kubectl describe pod` → `Reason: OOMKilled`).
    2. Compare the container memory limit with JVM total footprint: heap + metaspace + thread stacks + direct buffers + code cache. Heap alone being under the limit is not enough.
    3. Check flags: no fixed `-Xmx` larger than the limit; prefer `-XX:MaxRAMPercentage=~75`.
    4. Look at growth over time (container metrics / NMT `-XX:NativeMemoryTracking=summary` + `jcmd VM.native_memory`) to separate a leak from a too-small limit.
    5. If heap grows: heap dump on OOM / histogram; if native grows: direct buffers, thread count, glibc arenas (MALLOC_ARENA_MAX).
    """,
    ["137 = 128+9, SIGKILL", "Confirms OOMKilled via inspect/describe",
     "Knows JVM footprint > heap (metaspace, threads, direct memory)",
     "Uses MaxRAMPercentage / container-aware sizing",
     "Separates leak vs undersized limit with metrics over time"], t=150),

mcq("d1-08", "java", "JVM heap in containers",
    "Container limit is 2 GiB, no JVM flags set, modern JDK (17+). Roughly what max heap does the JVM pick by default?",
    ["2 GiB", "~1.5 GiB", "~512 MiB (25% of the limit)", "The host's RAM / 4"],
    2, "Container-aware JVMs default MaxRAMPercentage to 25% of the cgroup limit. That's often too conservative for a dedicated service container, so set it (e.g. 70–75%) explicitly.", t=25, d=2),

mcq("d1-09", "docker", "Container-to-container address",
    "In one compose project, `api` must reach Redis (service name `cache`). What host should api use?",
    ["localhost:6379", "127.0.0.1:6379", "cache:6379", "host.docker.internal:6379"],
    2, "Compose puts services on a shared network with DNS by service name. `localhost` inside a container is that container itself.", t=15, d=1),

bug("d1-10", "docker", "Compose file review",
    "Click the lines that will break or bite you.",
    """
    services:
      api:
        build: .
        environment:
          DB_HOST: localhost
          DB_PASSWORD: postgres
        depends_on:
          - db
        ports:
          - "8000:8000"
      db:
        image: postgres:16
        environment:
          POSTGRES_PASSWORD: postgres
        ports:
          - "5432:5432"
        volumes:
          - /var/lib/postgresql/data
    """, "yaml", [5, [7, 8], [17, 18]],
    """5: `localhost` is the api container; use `db`. 7–8: depends_on without a healthcheck condition doesn't wait for readiness. 17–18: an anonymous volume — data survives restarts but is orphaned and lost on `down -v`/recreate patterns; use a named volume. (Plain-text password and publishing 5432 are fine for local dev, worth a comment for anything shared.)""", t=60),

mcq("d1-11", "docker", ".dockerignore",
    "A `docker build` uploads a 1.8 GB build context for a 20 MB service. Best first move?",
    ["Use `--squash`", "Add a .dockerignore excluding .git, node_modules, build output, .env",
     "Switch to multi-stage", "Run `docker system prune`"],
    1, "The context is everything in the build directory unless ignored. .dockerignore also stops secrets like `.env` leaking into `COPY . .`.", t=15, d=1),

decision("d1-12", "docker", "Image tagging in CI",
    "Your team deploys `myapp:latest` to staging and prod. Last week prod pulled a half-tested image. Pick the tagging/promotion strategy.",
    ["Keep `latest` but add a manual approval step",
     "Tag every build with the git SHA; promote the *same digest* staging→prod; semver tags for releases",
     "Use date-based tags like `2026-12-14`",
     "Rebuild the image separately in the prod pipeline from the release branch"],
    1, "Immutable, traceable tags (SHA) plus promoting the identical digest means what you tested is what you ship. Rebuilding for prod reintroduces drift; `latest` is mutable by definition.",
    ["Immutable tag tied to the commit", "Promote by digest, don't rebuild",
     "Mentions rollback = redeploy previous digest"], t=60),

mcq("d1-13", "git", "Rebasing a shared branch",
    "You rebased `feature/search` (which a teammate also pushes to) onto main. Push is rejected. Safest correct action?",
    ["git push --force", "git push --force-with-lease, after telling your teammate",
     "git pull then push", "Delete the remote branch and re-push"],
    1, "`--force-with-lease` refuses to overwrite commits you haven't seen. Better still: don't rewrite branches others push to; merge main into it instead.", t=20),

mcq("d1-14", "git", "Fixup workflow",
    "Reviewer asks for a fix to a commit 3 back in your MR. Cleanest way to keep history tidy?",
    ["New commit 'fix review comments'",
     "`git commit --fixup <sha>` then `git rebase -i --autosquash main`",
     "`git reset --hard HEAD~3` and redo",
     "`git revert <sha>`"],
    1, "fixup + autosquash folds the change into the right commit. Many teams squash on merge anyway, so know your repo's convention.", t=20, d=2),

short("d1-15", "git", "Secret pushed to remote",
    "You pushed a commit containing a live AWS access key to a feature branch on the shared remote 10 minutes ago. What do you do, in order?",
    """
    1. Revoke/rotate the key immediately (IAM: deactivate + create new). Assume it's compromised — bots scrape pushes in minutes.
    2. Check CloudTrail for use of the key since the push.
    3. Remove from history: `git filter-repo` (or BFG) on the branch, force-push; ask anyone who fetched to re-clone/reset. Ask GitLab/GitHub admins to purge cached refs/MR diffs if needed.
    4. Add prevention: secret scanning / pre-commit hook (gitleaks), `.env` in .gitignore, use a secrets manager.
    5. Tell your lead / security — it's an incident, not a private mistake.
    """,
    ["Rotate FIRST, before history rewrite", "Checks for usage (CloudTrail)",
     "Purges history + force push", "Prevention (scanning/pre-commit)", "Reports it"], t=120),

mcq("d1-16", "git", "Find the regression",
    "A test passes on tag v2.3 and fails on main, 400 commits later. Fastest systematic approach?",
    ["Read every commit message", "`git bisect start main v2.3` then `git bisect run ./test.sh`",
     "`git blame` the test file", "Revert commits one at a time from HEAD"],
    1, "Bisect is a binary search: ~9 test runs for 400 commits, and `bisect run` automates it.", t=15, d=1),

decision("d1-17", "review", "The 1,200-line MR",
    "A mid-level engineer opens a 1,200-line MR that (a) refactors the HTTP client, (b) adds a new indexing endpoint, (c) bumps 14 dependencies. Release is in 3 days. Your move as the senior reviewer?",
    ["Approve with nits — they're competent and time is short",
     "Review it all in one sitting and leave 60 comments",
     "Ask to split into 3 MRs (deps bump, refactor, feature), review the risky one first; offer to pair on the split",
     "Reject and ask them to wait until after release"],
    2, "Big mixed MRs hide bugs and make rollback all-or-nothing. Splitting isolates risk (dep bumps can be rolled back alone). Offering help keeps it collaborative, not gatekeeping.",
    ["Splits by concern", "Prioritises by risk/release", "Keeps a rollback story", "Collaborative tone"], t=60),

review("d1-18", "review", "MR: docker-compose hardening", "docker-compose-hardening",
    """Open GitLab → `drills/docker-compose-hardening` → the open MR. Review it as you would at work: leave comments on lines. Then tick which issues you caught.""",
    ["Runs as root / no USER",
     "`COPY . .` before dependency install (cache)",
     "Secret (DB password / API key) baked into image ENV or committed",
     "Unpinned base image (`latest`)",
     "Shell-form CMD (signal handling)",
     "depends_on without healthcheck condition",
     "Docker socket mounted into app container",
     "DB_HOST=localhost inside container",
     "Named volume missing for Postgres data"],
    "Each of these appears in the diff. Socket mount is the most severe: it gives the container root on the host.", t=900),

mcq("d1-19", "python", "Mutable default argument",
    "What does this print?",
    ["[1] [2]", "[1] [1, 2]", "[1, 2] [1, 2]", "TypeError"],
    1, "Defaults are evaluated once at def time, so the same list is shared across calls. Use `bucket=None` then `bucket = [] if bucket is None else bucket`.",
    t=20, code="""
    def add(item, bucket=[]):
        bucket.append(item)
        return bucket

    print(add(1), add(2))
    """, lang="python"),

bug("d1-20", "python", "Late-binding closures",
    "This should register handlers that print 0, 1, 2. It prints 2, 2, 2. Click the line that causes it.",
    """
    handlers = []
    for i in range(3):
        handlers.append(lambda: print(i))

    for h in handlers:
        h()
    """, "python", [3],
    "Closures capture the variable, not the value; `i` is 2 when they run. Fix: `lambda i=i: print(i)` or `functools.partial(print, i)`.", t=30, d=1),

mcq("d1-21", "python", "`is` vs `==`",
    "Which comparison is a latent bug?",
    ["`if x is None:`", "`if status == 'done':`", "`if count is 1000:`", "`if flag is True:` where flag is a bool"],
    2, "`is` checks identity. Small ints are cached, larger ones may not be, so `is 1000` can be False for equal values. Use `==` for values; `is` for None/singletons.", t=20, d=1),

mcq("d1-22", "docker", "COPY vs ADD",
    "When is ADD actually preferable to COPY?",
    ["Always — it's a superset", "When copying a local tar you want auto-extracted into the image",
     "When copying directories", "When the file is large"],
    1, "ADD auto-extracts local tars and can fetch URLs (which bypasses cache control and checksum by default). Prefer COPY for clarity; use ADD only for the tar case.", t=15, d=1),

short("d1-23", "docker", "Build-time secret",
    "The build needs a private PyPI token to `pip install`. How do you use it without leaving it in any image layer?",
    """
    BuildKit secret mount:
    `RUN --mount=type=secret,id=pypi,env=PIP_INDEX_URL pip install -r requirements.txt`
    and `docker build --secret id=pypi,env=PIP_INDEX_URL .` (or src=file).
    The secret is mounted only for that RUN, never written to a layer. ARG/ENV values are visible in `docker history`, so don't use them for secrets. Multi-stage alone isn't enough if the secret ends up in the build stage's cache that you push.
    """,
    ["BuildKit `--mount=type=secret`", "Knows ARG/ENV leak via history",
     "Secret only lives for one RUN"], t=90),

mcq("d1-24", "docker", "exec format error",
    "Image built on your M-series Mac crashes on the EC2 x86 host with `exec format error`. Fix?",
    ["Use `--privileged`", "`docker buildx build --platform linux/amd64` (or multi-arch `linux/amd64,linux/arm64`)",
     "Switch base image to ubuntu", "Set `DOCKER_DEFAULT_PLATFORM` on the EC2 host"],
    1, "The image is arm64. Build for the target platform, ideally publishing a multi-arch manifest.", t=20, d=1),

lab("d1-25", "docker", "Shrink and fix the MR image",
    """With the lab running, clone `drills/docker-compose-hardening` from your local GitLab, check out the MR branch, and:
    1. `docker build -t hard:before .` and note the size (`docker images hard`).
    2. Fix the Dockerfile (pin base, cache order, non-root, exec form, .dockerignore).
    3. Rebuild as `hard:after`, compare sizes, push a commit to the MR.
    Target: under 10 minutes.""",
    """
    docker images hard --format '{{.Tag}} {{.Size}}'
    docker run --rm hard:after id -u      # must not print 0
    docker inspect hard:after -f '{{.Config.Cmd}} {{.Config.Entrypoint}}'   # exec form (JSON array)
    """,
    ["Image builds and runs", "Non-root uid", "Exec form", "Smaller than before", "Commit pushed to MR branch"], t=600),

mcq("d1-26", "docker", "Container exited — first command",
    "A container exited immediately after `docker compose up -d`. Fastest first look?",
    ["docker stats", "docker compose logs <svc> (and `docker inspect` for ExitCode/OOMKilled)",
     "docker network ls", "docker system df"],
    1, "Logs give the stack trace; inspect gives exit code and OOM flag. Muscle memory: `docker compose ps -a`, `logs --tail 100`, `inspect`.", t=15, d=1),

decision("d1-27", "systems", "Liveness probe design",
    "A teammate makes the liveness probe call `/health`, which checks Postgres and the downstream payments API. Reaction?",
    ["Good — a pod that can't reach the DB is unhealthy",
     "Liveness should only check the process itself; put dependency checks in readiness (and keep those cheap)",
     "Remove probes entirely",
     "Add longer timeouts to the liveness probe"],
    1, "If the DB blips, every pod fails liveness and gets restarted at once — a self-inflicted outage that also stampedes the DB on reconnect. Readiness just takes pods out of rotation.",
    ["Liveness = process deadlock/stuck only", "Dependencies → readiness", "Names cascading restart risk"], t=60),
]
