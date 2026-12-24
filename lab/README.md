# Drill lab — GitLab + AWS emulator + Celery

A local "work environment" for the review and hands-on drills.

| Service | URL | What it's for |
|---|---|---|
| GitLab CE | http://localhost:8929 (root / `LockIn-Lab-2026!x`) | 17 seeded merge requests to review under `drills/` |
| AWS emulator ([Moto](https://github.com/getmoto/moto) server) | http://localhost:4566 | SQS / S3 / DynamoDB / IAM labs with the real `aws` CLI |
| Redis | localhost:6379 | Celery broker |
| Celery workers ×2 | `docker compose … logs -f worker` | prefetch-starvation lab (d3-21) |

**Why not LocalStack?** Since March 2026 the LocalStack image needs an account and auth
token. Moto is open source, needs neither, and covers what these drills use. To try another
emulator (e.g. Floci, LocalEmu, fakecloud), set `AWS_EMULATOR_IMAGE` — they also listen on 4566.

## Start

Needs Docker (Desktop) with **~4 GB free RAM for GitLab**, Node 18+, and git.

```bash
node lab/lab.mjs up        # first run: pulls images, GitLab boots in 3–5 min, then seeds MRs
node lab/lab.mjs status    # URLs
node lab/lab.mjs seed --reset   # recreate the MR projects fresh (to redo a review)
node lab/lab.mjs down      # stop, keep data
node lab/lab.mjs nuke      # stop and delete everything
```

`up` creates a lab-only GitLab token for root (saved to `lab/.gitlab-token`, gitignored) and
pushes each scenario in `lab/reviews/<slug>/`: `base/` becomes `main`, `change/` becomes the
MR branch authored by "Juno Junior".

To clone a review repo: `git clone http://oauth2:$(cat lab/.gitlab-token)@localhost:8929/drills/docker-compose-hardening.git`

## AWS CLI against the emulator

```bash
export AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=us-east-1
alias awsl='aws --endpoint-url http://localhost:4566'
awsl sqs list-queues
```

PowerShell: `function awsl { aws --endpoint-url http://localhost:4566 @args }`.

State is in memory — restarting the `aws` container wipes it, which is handy for re-running labs.

## Ports clash?

Override with env vars before `up`: `GITLAB_PORT`, `GITLAB_SSH_PORT`. If you change
`GITLAB_PORT`, also set `GITLAB_URL` for the backend so the Drills page links match.
