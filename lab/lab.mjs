#!/usr/bin/env node
// DevLockIn drill lab helper. Zero dependencies — Node 18+, Docker, git.
//
//   node lab/lab.mjs up            start containers, wait for GitLab, create a token, seed MRs
//   node lab/lab.mjs seed [--reset]  (re)create the review projects + MRs
//   node lab/lab.mjs status        what's running, where to click
//   node lab/lab.mjs down          stop (keeps GitLab data)
//   node lab/lab.mjs nuke          stop and delete all lab volumes
//
// Works the same on Windows (PowerShell), macOS and Linux.

import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const LAB = dirname(fileURLToPath(import.meta.url));
const COMPOSE = join(LAB, "docker-compose.lab.yml");
const REVIEWS = join(LAB, "reviews");
const TOKEN_FILE = join(LAB, ".gitlab-token");
const PORT = process.env.GITLAB_PORT || "8929";
const GITLAB = process.env.GITLAB_URL || `http://localhost:${PORT}`;
const GROUP = "drills";
// Fixed, lab-only token so re-running `up` is idempotent. Never reuse it anywhere real.
const LAB_TOKEN = process.env.GITLAB_TOKEN || "glpat-devlockin-lab-0000000000";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.log("[lab]", ...a);

function run(cmd, args, opts = {}) {
  return execFileSync(cmd, args, { stdio: opts.quiet ? "pipe" : "inherit", encoding: "utf8", ...opts });
}
const compose = (...args) => run("docker", ["compose", "-f", COMPOSE, ...args]);

async function waitForGitlab(timeoutMin = 15) {
  const deadline = Date.now() + timeoutMin * 60_000;
  process.stdout.write("[lab] waiting for GitLab (first boot takes 3-5 min) ");
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${GITLAB}/users/sign_in`, { redirect: "manual" });
      if (res.status === 200) {
        console.log(" ready");
        return;
      }
    } catch {
      /* not up yet */
    }
    process.stdout.write(".");
    await sleep(5000);
  }
  throw new Error(`GitLab not ready after ${timeoutMin} min — check: docker logs devlockin-gitlab`);
}

function ensureToken() {
  if (existsSync(TOKEN_FILE)) return readFileSync(TOKEN_FILE, "utf8").trim();
  log("creating a lab personal access token for root (takes ~1 min)…");
  const ruby = `
    t = PersonalAccessToken.find_by_token('${LAB_TOKEN}')
    unless t
      t = User.find_by_username('root').personal_access_tokens.new(
        name: 'devlockin-lab', scopes: ['api', 'write_repository'], expires_at: 365.days.from_now)
      t.set_token('${LAB_TOKEN}')
      t.save!
    end
    puts 'token-ok'`;
  const out = run("docker", ["exec", "devlockin-gitlab", "gitlab-rails", "runner", ruby], { quiet: true });
  if (!out.includes("token-ok")) throw new Error("token creation failed:\n" + out);
  writeFileSync(TOKEN_FILE, LAB_TOKEN + "\n");
  return LAB_TOKEN;
}

async function api(token, method, path, body) {
  const res = await fetch(`${GITLAB}/api/v4${path}`, {
    method,
    headers: { "PRIVATE-TOKEN": token, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  return { status: res.status, data };
}

async function ensureGroup(token) {
  const got = await api(token, "GET", `/groups/${GROUP}`);
  if (got.status === 200) return got.data.id;
  const made = await api(token, "POST", "/groups", { name: GROUP, path: GROUP, visibility: "private" });
  if (made.status >= 300) throw new Error("group create failed: " + JSON.stringify(made.data));
  return made.data.id;
}

function git(cwd, ...args) {
  return run("git", args, {
    cwd,
    quiet: true,
    env: { ...process.env, GIT_TERMINAL_PROMPT: "0" },
  });
}

async function seedOne(token, groupId, slug, reset) {
  const meta = JSON.parse(readFileSync(join(REVIEWS, slug, "meta.json"), "utf8"));
  const full = encodeURIComponent(`${GROUP}/${slug}`);
  const existing = await api(token, "GET", `/projects/${full}`);
  if (existing.status === 200) {
    if (!reset) {
      log(`✓ ${slug} already seeded (use --reset to recreate)`);
      return;
    }
    await api(token, "DELETE", `/projects/${full}`);
    for (let i = 0; i < 30; i++) {
      // deletion is async; wait for the path to free up
      if ((await api(token, "GET", `/projects/${full}`)).status === 404) break;
      await sleep(2000);
    }
  }
  const proj = await api(token, "POST", "/projects", {
    name: slug, path: slug, namespace_id: groupId, default_branch: "main", visibility: "private",
  });
  if (proj.status >= 300) throw new Error(`project ${slug}: ` + JSON.stringify(proj.data));

  const work = mkdtempSync(join(tmpdir(), `drill-${slug}-`));
  try {
    const host = new URL(GITLAB);
    const remote = `${host.protocol}//oauth2:${token}@${host.host}/${GROUP}/${slug}.git`;
    git(work, "init", "-q", "-b", "main");
    git(work, "config", "user.name", "Team Lead");
    git(work, "config", "user.email", "lead@drills.local");
    cpSync(join(REVIEWS, slug, "base"), work, { recursive: true });
    git(work, "add", "-A");
    git(work, "commit", "-q", "-m", "Initial import");
    git(work, "remote", "add", "origin", remote);
    git(work, "push", "-q", "origin", "main");

    git(work, "checkout", "-q", "-b", meta.branch);
    cpSync(join(REVIEWS, slug, "change"), work, { recursive: true });
    git(work, "add", "-A");
    git(work, "-c", "user.name=Juno Junior", "-c", "user.email=juno@drills.local",
        "commit", "-q", "-m", meta.title);
    git(work, "push", "-q", "origin", meta.branch);
  } finally {
    rmSync(work, { recursive: true, force: true });
  }

  const mr = await api(token, "POST", `/projects/${proj.data.id}/merge_requests`, {
    source_branch: meta.branch, target_branch: "main", title: meta.title, description: meta.description,
  });
  if (mr.status >= 300) throw new Error(`MR ${slug}: ` + JSON.stringify(mr.data));
  log(`✓ ${slug} → ${mr.data.web_url}`);
}

async function seed(reset) {
  const token = ensureToken();
  const groupId = await ensureGroup(token);
  for (const slug of readdirSync(REVIEWS).sort()) {
    if (existsSync(join(REVIEWS, slug, "meta.json"))) await seedOne(token, groupId, slug, reset);
  }
}

function status() {
  try {
    compose("ps");
  } catch {
    /* compose prints its own error */
  }
  console.log(`
  GitLab      ${GITLAB}   (user: root / password: see docker-compose.lab.yml)
  Reviews     ${GITLAB}/${GROUP}
  AWS (moto)  http://localhost:4566   e.g. aws --endpoint-url http://localhost:4566 --region us-east-1 sqs list-queues
              (any dummy credentials: AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test)
  Redis       localhost:6379
  Celery      docker compose -f lab/docker-compose.lab.yml logs -f worker
`);
}

const [cmd = "status", ...rest] = process.argv.slice(2);
try {
  if (cmd === "up") {
    compose("up", "-d", "--build");
    await waitForGitlab();
    await seed(false);
    status();
  } else if (cmd === "seed") {
    await waitForGitlab(1);
    await seed(rest.includes("--reset"));
  } else if (cmd === "status") {
    status();
  } else if (cmd === "down") {
    compose("down");
  } else if (cmd === "nuke") {
    compose("down", "-v");
    rmSync(TOKEN_FILE, { force: true });
  } else {
    console.log("usage: node lab/lab.mjs up|seed [--reset]|status|down|nuke");
    process.exit(1);
  }
} catch (e) {
  console.error("[lab] " + (e.message || e));
  process.exit(1);
}
