from common import *

DAY = 6
THEME = "Git recovery, CI/CD and container ops"

ITEMS = [
mcq("d6-01", "git", "reset --soft",
    "You run `git reset --soft HEAD~1`. Where do the last commit's changes end up?",
    ["Discarded entirely, recoverable only from the reflog", "Staged in the index", "Unstaged in the working tree", "In a new stash entry"],
    1, "`--soft` moves only the branch pointer. `--mixed` (default) also resets the index, so changes become unstaged. `--hard` resets the working tree too.", t=15, d=1),

mcq("d6-02", "git", "What the reflog can't save",
    "After `git reset --hard HEAD~2`, which work can the reflog NOT bring back?",
    ["The two commits you dropped", "Edits that were never staged or committed", "A commit you amended an hour ago", "The tip of a branch you just deleted locally"],
    1, "The reflog records where refs pointed, so anything committed is recoverable until gc. Unstaged edits never became git objects. (Staged-only content may survive as a dangling blob: `git fsck --lost-found`.)", t=20, d=1),

mcq("d6-03", "git", "Re-merging a reverted merge",
    "A feature merge was reverted on main with `git revert -m 1 <merge>`. The team fixes the branch with one new commit and merges it again. What lands on main?",
    ["The whole feature plus the fix", "Only the new fix commit's changes", "Nothing: git refuses the merge", "A conflict on every file in the feature"],
    1, "The original commits are already ancestors of main, so git considers them merged. Revert the revert first, then merge the fix (or rebase the branch into new commits).", t=35, d=3),

mcq("d6-04", "git", "--force-with-lease gap",
    "When can a plain `git push --force-with-lease` still overwrite a teammate's commits?",
    ["When the remote branch is protected", "When your IDE fetched in the background after they pushed",
     "When they pushed more than one commit", "When your branch has been rebased onto a newer main"],
    1, "The lease compares the remote with your remote-tracking ref. A background fetch updates that ref without you looking at it, so the check passes. Add `--force-if-includes` or pin the expected SHA.", t=30, d=3),

mcq("d6-05", "git", "After a squash merge",
    "Your MR was squash-merged. You keep committing on the same branch and open a second MR. It shows old changes and conflicts. Why?",
    ["Squash merges rewrite the feature branch", "main has the content but not your original commits",
     "The merge base moved to the squash commit", "GitLab caches the diff from the first MR"],
    1, "The squash commit has no ancestry link to your commits, so the merge base stays at the old fork point. Start a fresh branch from main, or `git rebase --onto main <last-merged-commit>`.", t=30, d=2),

mcq("d6-06", "git", "Ignoring a tracked file",
    "`config/local.yml` is already committed. You add it to `.gitignore`, but edits still show in `git status`. What makes git stop tracking it and keep your copy?",
    ["git clean -fX config/local.yml", "git rm --cached config/local.yml", "git checkout -- config/local.yml", "git update-ref -d config/local.yml"],
    1, "Ignore rules apply only to untracked files. `rm --cached` removes it from the index but leaves it on disk. Teammates' copies get deleted when they pull that commit, so warn them. If it held secrets, rotate them.", t=20, d=1),

mcq("d6-07", "docker", "Deleting files in a later layer",
    "Image size doesn't drop after adding this. Why?",
    ["`rm` runs before the COPY because of build caching", "The tarball still exists in the earlier layer",
     "Docker only reclaims space after `docker image prune`", "`rm -rf` needs root and silently fails"],
    1, "Layers are additive; a delete only writes a whiteout entry. Download, extract and delete within one RUN, or use a multi-stage build and copy only the result.", t=20, d=1,
    code="""
    COPY toolchain.tar.gz /tmp/
    RUN tar -xzf /tmp/toolchain.tar.gz -C /opt
    RUN rm -rf /tmp/toolchain.tar.gz
    """, lang="dockerfile"),

mcq("d6-08", "docker", "Missing node_modules",
    "The image runs `npm ci` in `/app`. Compose mounts `./:/app` for hot reload, and the app dies with 'Cannot find module'. Why?",
    ["npm ci installs to the global folder inside containers", "The bind mount hides the image's /app/node_modules",
     "Compose skips RUN steps when a volume is present", "The container user can't read files owned by the host"],
    1, "A bind mount replaces the directory's view with the host's. Common fix: an extra anonymous or named volume at `/app/node_modules`.", t=20, d=1),

mcq("d6-09", "docker", "ARG scope",
    "`ARG VERSION=1.4` appears before `FROM base:${VERSION}`. Later, `RUN echo $VERSION` prints an empty line. Fix?",
    ["Replace `$VERSION` with `${VERSION}` in the RUN", "Repeat `ARG VERSION` after the FROM",
     "Move the RUN above the FROM line", "Pass `--build-arg VERSION` at build time as well"],
    1, "An ARG before the first FROM is outside every build stage. Redeclare it (no default needed) inside each stage that uses it.", t=20, d=2),

mcq("d6-10", "docker", "Latency spikes at 40% CPU",
    "A pod has a CPU limit of 1 and averages 40% usage, yet p99 latency spikes. `container_cpu_cfs_throttled_periods_total` keeps climbing. What's going on?",
    ["The node is overcommitted and evicting the pod", "Bursts use up the CFS quota early in a period, then threads wait",
     "The kernel is swapping the process's memory to disk", "The pod's CPU request is too high to be scheduled well"],
    1, "Quota is enforced per period (100 ms by default). Eight busy threads burn a 1-CPU quota in 12.5 ms, then stall for the rest. Raise or remove the limit, or cut thread parallelism. Averages hide it.", t=35, d=3),

mcq("d6-11", "docker", "502s on every rollout",
    "Each Kubernetes rolling update causes a few seconds of 502s, though readiness probes are correct. Most likely missing piece?",
    ["A PodDisruptionBudget for the deployment", "A short preStop delay plus graceful shutdown on SIGTERM",
     "A higher `maxSurge` so more new pods start at once", "A liveness probe with a lower failure threshold"],
    1, "Endpoint removal and SIGTERM happen concurrently, so traffic still arrives at a pod that's exiting. A short preStop sleep lets endpoints propagate; then the app drains in-flight requests within terminationGracePeriodSeconds.", t=35, d=3),

mcq("d6-12", "systems", "GitLab cache vs artifacts",
    "The build job compiles `dist/`, and the deploy job needs exactly that output. Which GitLab CI feature should carry it?",
    ["cache, keyed on the commit SHA", "artifacts", "A shared runner volume", "Either: they behave the same way"],
    1, "Artifacts are uploaded per job and passed to later stages reliably. Cache is a best-effort speed-up that may be missing or stale, and suits dependency downloads.", t=15, d=1),

mcq("d6-13", "git", "Bisect exit codes",
    "In a `git bisect run ./check.sh` script, some old commits don't compile. What should the script return for those?",
    ["0", "1", "125", "255"],
    2, "125 means 'can't test this one, skip it'. 0 is good; 1-127 (except 125) is bad; 128 and above aborts the bisect.", t=15, d=2),

bug("d6-14", "docker", "GitLab pipeline",
    "Click the lines you'd block this pipeline on.",
    """
    stages: [test, build, deploy]

    test:
      stage: test
      image: python:3.12-slim
      script:
        - pip install -r requirements.txt
        - pytest
      allow_failure: true

    build:
      stage: build
      image: docker:27
      services: ["docker:27-dind"]
      script:
        - docker login -u ci -p Pr0dRegistry! registry.example.com
        - docker build -t registry.example.com/api:latest .
        - docker push registry.example.com/api:latest

    deploy:
      stage: deploy
      script:
        - ssh -o StrictHostKeyChecking=no deploy@prod "docker compose pull && docker compose up -d"
      rules:
        - when: always
    """, "yaml", ["allow_failure: true", "-p Pr0dRegistry!", ["docker build -t", "docker push"], "StrictHostKeyChecking=no", "- when: always"],
    """`allow_failure: true` lets broken code through the test gate. The registry password is committed, and also lands in process args: use masked CI variables with `--password-stdin`. Only tagging `latest` leaves nothing to roll back to: tag with `$CI_COMMIT_SHA`. `StrictHostKeyChecking=no` accepts a man-in-the-middle: pin known_hosts. `when: always` deploys every branch, even after a failed build: restrict to the default branch.""", t=90, d=2),

bug("d6-15", "docker", "Deployment manifest",
    "Click every line that is a real production risk.",
    """
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: checkout
    spec:
      replicas: 4
      strategy:
        type: RollingUpdate
        rollingUpdate:
          maxUnavailable: 100%
      selector:
        matchLabels: { app: checkout }
      template:
        metadata:
          labels: { app: checkout }
        spec:
          containers:
            - name: checkout
              image: registry.example.com/checkout:latest
              securityContext:
                privileged: true
              env:
                - name: DB_PASSWORD
                  value: "hunter2-prod"
              livenessProbe:
                httpGet: { path: /health/db, port: 8080 }
              readinessProbe:
                httpGet: { path: /ready, port: 8080 }
    """, "yaml", ["maxUnavailable: 100%", "checkout:latest", "privileged: true", 'value: "hunter2-prod"', "path: /health/db"],
    """`maxUnavailable: 100%` allows every replica to go down at once. `latest` makes rollbacks and node-to-node consistency guesswork. `privileged: true` gives near-root access to the node. The password belongs in a Secret (`valueFrom.secretKeyRef`). A liveness probe that checks the DB restarts every pod when the DB blips. Also worth a comment: no resource requests or limits.""", t=75, d=2),

bug("d6-16", "docker", "Container entrypoint",
    "This entrypoint runs in every one of 6 replicas. Shutdown is slow and deploys sometimes fail on migrations. Click the lines responsible.",
    """
    #!/bin/sh
    set -eu

    echo "starting $APP_NAME"
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput

    gunicorn app.wsgi --bind 0.0.0.0:8000 --workers 4
    """, "bash", ["manage.py migrate", "gunicorn app.wsgi"],
    """`migrate` in the entrypoint means six replicas race to alter the schema: run it once as a separate job before rollout. gunicorn is a child of the shell, which stays PID 1 and doesn't forward SIGTERM: use `exec gunicorn ...`.""", t=40, d=2),

bug("d6-17", "systems", "Release script",
    "This runs on a production box. Click the dangerous lines.",
    """
    #!/bin/bash
    RELEASE_DIR=$1
    BACKUP=/var/backups/app

    curl -s http://tools.example.com/install.sh | sudo bash
    cp -r /srv/app $BACKUP
    cd /srv/releases/$RELEASE_DIR
    rm -rf ./*
    tar -xzf /tmp/app.tar.gz
    kill -9 $(pgrep -f app-server)
    ./app-server &
    echo "deployed"
    """, "bash", [["#!/bin/bash", "cd /srv/releases", "rm -rf"], "install.sh | sudo bash", "kill -9"],
    """No `set -euo pipefail`, so if the `cd` fails, `rm -rf ./*` runs in whatever directory you started in; an empty `$1` wipes every release. Piping plain HTTP into root bash runs whatever the network returns. `kill -9` drops in-flight requests: send SIGTERM, wait, then escalate. The backgrounded process also has no supervisor: use systemd.""", t=60, d=2),

decision("d6-18", "systems", "The flaky test",
    "One integration test fails about 5% of runs. People now press Retry without looking. What do you do first?",
    ["Add automatic retries (up to 3) for the whole suite", "Quarantine it from the blocking gate, with an owner and a deadline",
     "Delete it, since a flaky test has no value to anyone", "Freeze merges until someone finds the root cause"],
    1, "The main harm is that people stop trusting red builds. Quarantining restores the signal today, and the owner plus deadline stops it being a quiet delete. Suite-wide retries hide real race conditions.",
    ["Protects trust in the gate", "Still runs and records the test", "Named owner and expiry", "Notes the flake may be a real race in the product"], t=60),

decision("d6-19", "git", "Branching model",
    "Eight engineers, one service, daily deploys wanted. Feature branches currently live 2-3 weeks and merges hurt. What do you propose?",
    ["GitFlow with develop, release and hotfix branches", "Short-lived branches into main, unfinished work behind flags",
     "One integration branch merged to main every sprint", "Everyone rebases their long branch on main each morning"],
    1, "Merge pain grows with divergence time. Small batches plus flags separate merging from releasing. GitFlow suits versioned software with several supported releases, not a continuously deployed service.",
    ["Names batch size as the cause", "Feature flags for incomplete work", "Fast, trusted CI as a prerequisite", "Flag clean-up plan"], t=60),

decision("d6-20", "docker", "Where migrations run",
    "Your service deploys by rolling update, so old and new code overlap for minutes. How should schema migrations ship?",
    ["On application startup, guarded by a lock", "A pre-deploy job, with only backward-compatible changes",
     "By hand, during a scheduled maintenance window", "After the rollout, once all the old pods are gone"],
    1, "Old code must keep working against the new schema during overlap and after a rollback. One job runs once and fails loudly before any pod changes. Destructive steps ship in a later release (expand, then contract).",
    ["Old and new code overlap", "Expand/contract", "Rollback still works", "Lock timeout on DDL"], t=75, d=3),

short("d6-21", "git", "main was force-pushed",
    "Someone force-pushed main and five commits from this morning are gone from the remote. Write your recovery steps.",
    """
    1. Tell the team: stop pushing and pulling main.
    2. Find the old tip: any clone that had it (`git reflog show origin/main`), the CI pipeline's commit SHA, or GitLab's push event / activity log.
    3. Pin it: `git branch rescue <sha>` and check with `git log --oneline origin/main..rescue`.
    4. If the force-push also added wanted commits, cherry-pick them onto rescue.
    5. Restore: `git push --force-with-lease=main:<current-bad-sha> origin rescue:main`.
    6. Prevent: protect main (no force push), merge only through MRs.
    """,
    ["Freeze pushes first", "Finds old SHA (reflog, CI or server events)", "Creates a branch at the SHA before anything else",
     "Checks for new commits worth keeping", "Restores with a lease, not blind force", "Branch protection afterwards"], t=150),

short("d6-22", "systems", "A 40-minute pipeline",
    "CI takes 40 minutes and people batch huge MRs to avoid it. How do you get it under 10? List steps in the order you'd do them.",
    """
    1. Measure: per-job duration, queue time and critical path. Don't guess.
    2. Queue time high? Add or autoscale runners.
    3. Cache dependencies on the lockfile hash; reuse Docker layers (`--cache-from` / BuildKit registry cache).
    4. Make it a DAG (`needs:`) so jobs don't wait for whole stages.
    5. Split tests in parallel by recorded timing; fix the slowest few.
    6. Run only what changed on MRs; run the full suite on main or nightly.
    7. Fail fast: lint and unit tests first. Track p50/p95 duration so it doesn't creep back.
    """,
    ["Measures the critical path first", "Separates queue time from run time", "Dependency / layer caching", "Parallel or sharded tests",
     "DAG or changed-only jobs", "Keeps a full run somewhere"], t=150),

config("d6-23", "docker", "GitLab CI from memory",
    "Write a `.gitlab-ci.yml` that runs pytest on MRs and main, builds an image tagged with the commit SHA on main only, and deploys to production with a manual click. No secrets in the file.",
    """
    stages: [test, build, deploy]

    test:
      stage: test
      image: python:3.12-slim
      variables:
        PIP_CACHE_DIR: "$CI_PROJECT_DIR/.pip"
      cache:
        key: { files: [requirements.txt] }
        paths: [.pip]
      script:
        - pip install -r requirements.txt
        - pytest --junitxml=report.xml
      artifacts:
        when: always
        reports: { junit: report.xml }
      rules:
        - if: $CI_PIPELINE_SOURCE == "merge_request_event"
        - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

    build:
      stage: build
      image: docker:27
      services: ["docker:27-dind"]
      variables:
        DOCKER_TLS_CERTDIR: "/certs"
      script:
        - echo "$CI_REGISTRY_PASSWORD" | docker login -u "$CI_REGISTRY_USER" --password-stdin "$CI_REGISTRY"
        - docker build -t "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA" .
        - docker push "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
      rules:
        - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

    deploy:
      stage: deploy
      image: alpine:3.20
      environment: production
      resource_group: production
      script:
        - ./deploy.sh "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
      rules:
        - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
          when: manual
    """,
    ["Three stages in order", "Rules for MR and default branch", "Dependency cache keyed on the requirements file", "Image tagged with commit SHA",
     "Registry login from CI variables via stdin", "Manual production job limited to main", "Bonus: resource_group so deploys don't overlap"], t=420),

review("d6-24", "review", "MR: deploy pipeline", "ci-deploy-pipeline",
    "Open the `drills/ci-deploy-pipeline` MR in GitLab. It gives the team one-click deploys. Leave line comments, then tick what you caught.",
    ["Tests can't fail the pipeline (`|| true`)",
     "Production deploy runs from any branch, with no manual gate",
     "Secrets printed to the job log (`env` / `set -x`)",
     "AWS keys committed in the variables block",
     "Image tagged only `latest`, so no rollback target",
     "Migration runs after new code is already live",
     "Smoke test ignores HTTP errors (curl without `-f`)",
     "Concurrent deploys can overlap (no resource_group or lock)"],
    "All present. The worst pair is tests that can't fail plus deploys from any branch: every push goes to production unchecked. The committed keys need rotating, not just removing.", t=720),

review("d6-25", "review", "MR: Kubernetes rollout", "k8s-checkout-rollout",
    "Open the `drills/k8s-checkout-rollout` MR. The service handles payments traffic. Review the manifests as the on-call engineer.",
    ["Service selector doesn't match the pod labels",
     "Readiness probe port differs from the container port",
     "Liveness probe depends on an external payment provider",
     "Memory limit is below the JVM's -Xmx",
     "Secret value stored in a ConfigMap",
     "PodDisruptionBudget blocks every node drain (minAvailable equals replicas)",
     "terminationGracePeriodSeconds of 0 drops in-flight payments",
     "HPA minReplicas of 1 undoes the 3-replica setting"],
    "All present. The selector mismatch means zero traffic reaches the pods, so it's the first blocker. The liveness check is the subtle one: a provider outage would restart your whole fleet.", t=720),

lab("d6-26", "git", "Automated bisect",
    """Build a throwaway repo with 20 commits where commit 13 breaks a check, then let git find it without testing by hand.
    1. In an empty folder: `git init`, then loop 1-20 writing `value.txt` (write `bad` from 13 onward) and commit each as `c1` … `c20`.
    2. Use `git bisect run` with a one-line check.
    3. Return the repo to its original branch.""",
    """
    git bisect log | tail -2      # names the first bad commit: c13 (run before the reset)
    git status                    # after the reset: back on your branch
    """,
    ["Marked a good and a bad commit", "Used `git bisect run`, not manual steps", "Found c13", "Finished with `git bisect reset`"], t=300,
    model="""
    git init -q bisect-lab && cd bisect-lab
    for i in $(seq 1 20); do
      if [ $i -ge 13 ]; then echo "bad $i" > value.txt; else echo "ok $i" > value.txt; fi
      git add value.txt && git commit -qm "c$i"
    done
    git bisect start HEAD HEAD~19
    git bisect run sh -c '! grep -q bad value.txt'
    git bisect log | tail -2
    git bisect reset
    """),

lab("d6-27", "git", "Rescue lost commits",
    """In a scratch repo, make three commits. Run `git reset --hard HEAD~2`, then also delete a second branch that held one unmerged commit. Recover all of it using only git.""",
    """
    git log --oneline --all       # all three commits plus the unmerged one are reachable again
    """,
    ["Used `git reflog` to find the old tip", "Restored the main branch", "Recreated the deleted branch at the right SHA", "Can say why uncommitted edits would be gone"], t=240,
    model="""
    git reflog                              # find the SHA before the reset, and the side branch's tip
    git reset --hard <sha-before-reset>     # or: git branch rescue <sha>
    git branch side <sha-of-side-tip>
    """),
]
