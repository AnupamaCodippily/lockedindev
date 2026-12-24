import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  DrillItem,
  DrillMeta,
  DrillMode,
  DrillResult,
  DrillStats,
  api,
} from "../api";
import Markdown from "../components/Markdown";

// Zero-token practice loop: timed, auto-graded where possible, self-checked
// against a rubric otherwise. Wrong or slow answers go to the redo queue.

type Tab = "run" | "stats";

interface Done {
  item: DrillItem;
  result: DrillResult;
  elapsed: number;
}

const KIND_LABEL: Record<string, string> = {
  mcq: "Quick check",
  decision: "Decision",
  bug: "Spot the bug",
  short: "Explain",
  config: "Write it",
  review: "MR review",
  lab: "Hands-on lab",
};

function fmt(sec: number): string {
  const s = Math.max(0, Math.round(sec));
  const m = Math.floor(s / 60);
  return m ? `${m}:${String(s % 60).padStart(2, "0")}` : `${s}s`;
}

// Stable per-item shuffle so the right answer isn't always in the same slot.
function shuffled(n: number, key: string): number[] {
  const order = Array.from({ length: n }, (_, i) => i);
  let h = 2166136261;
  for (const ch of key) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  for (let i = n - 1; i > 0; i--) {
    h = Math.imul(h ^ (h >>> 15), 2246822507) >>> 0;
    const j = h % (i + 1);
    [order[i], order[j]] = [order[j], order[i]];
  }
  return order;
}

export default function Drills() {
  const [tab, setTab] = useState<Tab>("run");
  const [meta, setMeta] = useState<DrillMeta | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [mode, setMode] = useState<DrillMode | null>(null);
  const [queue, setQueue] = useState<DrillItem[]>([]);
  const [idx, setIdx] = useState(0);
  const [done, setDone] = useState<Done[]>([]);
  const [skill, setSkill] = useState("");
  const [speedN, setSpeedN] = useState(10);

  const loadMeta = useCallback(() => {
    api.drillMeta().then(setMeta).catch((e) => setError(String(e)));
  }, []);
  useEffect(loadMeta, [loadMeta]);

  async function start(m: DrillMode, day?: number) {
    setError(null);
    try {
      const res = await api.drillSession(m, { day, n: speedN, skill: skill || undefined });
      if (!res.items.length) {
        setError(m === "redo" ? "Redo queue is empty — nice." : "No items for that selection.");
        return;
      }
      setMode(m);
      setQueue(res.items);
      setIdx(0);
      setDone([]);
      setTab("run");
    } catch (e) {
      setError(String(e));
    }
  }

  function finishItem(d: Done) {
    setDone((x) => [...x, d]);
  }

  function next() {
    setIdx((i) => i + 1);
  }

  function quit() {
    setMode(null);
    setQueue([]);
    loadMeta();
  }

  const running = mode !== null && idx < queue.length;
  const finished = mode !== null && idx >= queue.length;

  return (
    <div className="drills">
      <div className="page-head">
        <div>
          <h1>Drills</h1>
          <p className="muted">
            Timed reps. Wrong or slower than 1.5× target → redo queue, until you get it right on time twice.
          </p>
        </div>
        <div className="drill-tabs">
          <button className={tab === "run" ? "seg active" : "seg"} onClick={() => setTab("run")}>
            Practice
          </button>
          <button className={tab === "stats" ? "seg active" : "seg"} onClick={() => setTab("stats")}>
            Stats
          </button>
        </div>
      </div>

      {error && <div className="card error">{error}</div>}

      {tab === "stats" && <StatsView onReset={loadMeta} />}

      {tab === "run" && !mode && meta && (
        <Launcher
          meta={meta}
          skill={skill}
          setSkill={setSkill}
          speedN={speedN}
          setSpeedN={setSpeedN}
          start={start}
        />
      )}

      {tab === "run" && running && (
        <Runner
          key={`${mode}-${idx}-${queue[idx].id}`}
          item={queue[idx]}
          mode={mode!}
          pos={idx + 1}
          total={queue.length}
          lab={meta?.lab}
          onDone={finishItem}
          onNext={next}
          onQuit={quit}
        />
      )}

      {tab === "run" && finished && (
        <Summary done={done} onRedo={() => start("redo")} onSpeed={() => start("speed")} onBack={quit} />
      )}
    </div>
  );
}

// ------------------------------------------------------------------ launcher
function Launcher(props: {
  meta: DrillMeta;
  skill: string;
  setSkill: (s: string) => void;
  speedN: number;
  setSpeedN: (n: number) => void;
  start: (m: DrillMode, day?: number) => void;
}) {
  const { meta, skill, setSkill, speedN, setSpeedN, start } = props;
  const tracks = [...new Set(meta.days.map((d) => d.track))]; // null (the main plan) sorts first by day
  return (
    <>
      {tracks.map((track) => (
        <section key={track ?? "plan"}>
          {track && (
            <>
              <h2>{track}</h2>
              <p className="small muted">Self-paced track, separate from the day plan. Start it whenever you like.</p>
            </>
          )}
          <div className="grid">
            {meta.days
              .filter((d) => d.track === track)
              .map((d, i) => (
                <div key={d.day} className={`card day-card ${d.day === meta.today_day ? "today" : ""}`}>
                  <div className="day-head">
                    <strong>{track ? `Part ${i + 1}` : `Day ${d.day}`}</strong>
                    {d.day === meta.today_day && <span className="pill">today</span>}
                  </div>
                  <div className="small muted">{d.theme}</div>
                  <div className="bar">
                    <div className="bar-fill" style={{ width: `${(100 * d.done) / Math.max(1, d.total)}%` }} />
                  </div>
                  <div className="small muted">
                    {d.done}/{d.total} attempted · {d.clean} clean
                  </div>
                  <button onClick={() => start("day", d.day)}>{track ? `Start part ${i + 1}` : `Start day ${d.day}`}</button>
                </div>
              ))}
          </div>
        </section>
      ))}

      <div className="grid">
        <div className="card">
          <h3>⚡ Speed round</h3>
          <p className="small muted">
            Auto-graded only (quick checks, decisions, bug spotting). Weighted toward your misses and slow items.
          </p>
          <label>Skill</label>
          <select value={skill} onChange={(e) => setSkill(e.target.value)}>
            <option value="">All skills</option>
            {meta.skills.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <label>Items</label>
          <select value={speedN} onChange={(e) => setSpeedN(Number(e.target.value))}>
            {[5, 10, 15, 20, 30].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
          <button onClick={() => start("speed")}>Go</button>
        </div>

        <div className="card">
          <h3>🔁 Redo queue</h3>
          <p className="small muted">Items you missed or answered too slowly.</p>
          <div className="big-number">{meta.redo_count}</div>
          <button disabled={!meta.redo_count} onClick={() => start("redo")}>
            Drill the redo queue
          </button>
        </div>

        <div className="card">
          <h3>🧪 Lab</h3>
          <p className="small muted">
            MR reviews live in a local GitLab; AWS labs run against a local emulator. Start with{" "}
            <code>node lab/lab.mjs up</code>.
          </p>
          <p className="small">
            <a href={meta.lab.group} target="_blank" rel="noreferrer">
              GitLab review projects ↗
            </a>
            <br />
            AWS endpoint: <code>{meta.lab.aws}</code>
          </p>
        </div>
      </div>

      <div className="card small muted">
        Keys: <code>1–9</code> pick an option · <code>Enter</code> submit / next · <code>Ctrl+Enter</code> reveal on
        written answers · click code lines to mark bugs.
      </div>
    </>
  );
}

// -------------------------------------------------------------------- runner
function Runner(props: {
  item: DrillItem;
  mode: DrillMode;
  pos: number;
  total: number;
  lab?: DrillMeta["lab"];
  onDone: (d: Done) => void;
  onNext: () => void;
  onQuit: () => void;
}) {
  const { item, mode, pos, total, lab, onDone, onNext, onQuit } = props;
  const startedAt = useRef(performance.now());
  const [now, setNow] = useState(performance.now());
  const [stoppedAt, setStoppedAt] = useState<number | null>(null);

  const [choice, setChoice] = useState<number | null>(null);
  const [lines, setLines] = useState<Set<number>>(new Set());
  const [draft, setDraft] = useState("");
  const [revealed, setRevealed] = useState(false);
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const [result, setResult] = useState<DrillResult | null>(null);
  const [key, setKey] = useState<DrillResult["reveal"] | null>(null);
  const [busy, setBusy] = useState(false);

  const auto = item.kind === "mcq" || item.kind === "decision" || item.kind === "bug";
  const order = useMemo(() => shuffled(item.options?.length ?? 0, item.id), [item]);

  useEffect(() => {
    if (stoppedAt !== null) return;
    const t = setInterval(() => setNow(performance.now()), 200);
    return () => clearInterval(t);
  }, [stoppedAt]);

  const elapsed = ((stoppedAt ?? now) - startedAt.current) / 1000;
  const ratio = elapsed / item.target_sec;
  const timerClass = ratio > 1.5 ? "timer over" : ratio > 1 ? "timer late" : "timer";

  function stopClock(): number {
    const t = performance.now();
    if (stoppedAt === null) setStoppedAt(t);
    return ((stoppedAt ?? t) - startedAt.current) / 1000;
  }

  async function submit(override?: { choice?: number }) {
    if (busy || result) return;
    let response: Record<string, unknown>;
    if (item.kind === "mcq" || item.kind === "decision") {
      const c = override?.choice ?? choice;
      if (c === null || c === undefined) return;
      response = { choice: c };
    } else if (item.kind === "bug") {
      response = { lines: [...lines] };
    } else {
      if (!revealed) return;
      response = { checked: [...checked] };
    }
    const secs = stopClock();
    setBusy(true);
    try {
      const res = await api.drillAttempt({ item_id: item.id, response, elapsed_sec: secs, mode });
      setResult(res);
      onDone({ item, result: res, elapsed: secs });
    } finally {
      setBusy(false);
    }
  }

  function reveal() {
    stopClock();
    setRevealed(true);
    api.drillKey(item.id).then(setKey).catch(() => setKey({}));
  }

  // keyboard: digits pick, Enter submits/advances, Ctrl+Enter reveals
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const tag = (e.target as HTMLElement)?.tagName;
      const typing = tag === "TEXTAREA" || tag === "INPUT" || tag === "SELECT";
      if (e.key === "Enter" && tag === "BUTTON") return; // let the focused button handle it
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && !auto && !revealed) {
        e.preventDefault();
        reveal();
        return;
      }
      if (typing) return;
      if (result && (e.key === "Enter" || e.key === "ArrowRight")) {
        e.preventDefault();
        onNext();
        return;
      }
      if ((item.kind === "mcq" || item.kind === "decision") && /^[1-9]$/.test(e.key)) {
        const slot = Number(e.key) - 1;
        if (slot < order.length && !result) {
          setChoice(order[slot]);
          if (item.kind === "mcq") submit({ choice: order[slot] });
        }
        return;
      }
      if (e.key === "Enter" && !result) {
        e.preventDefault();
        if (auto) submit();
        else if (!revealed) reveal();
        else submit();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const codeLines = item.code?.src.split("\n") ?? [];
  const bugSet = new Set((result?.reveal.bug_lines ?? []).flat());
  const mrUrl = item.mr && lab ? `${lab.group}/${item.mr}/-/merge_requests` : null;

  return (
    <div className="card drill-card">
      <div className="drill-top">
        <div className="drill-tags">
          <span className="pill">{pos}/{total}</span>
          <span className={`pill kind-${item.kind}`}>{KIND_LABEL[item.kind] ?? item.kind}</span>
          <span className="pill">{item.skill}</span>
          <span className="pill">day {item.day}</span>
          <span className="pill">{"●".repeat(item.difficulty)}</span>
        </div>
        <div className={timerClass}>
          {fmt(elapsed)} <span className="muted">/ {fmt(item.target_sec)}</span>
        </div>
      </div>

      <h2 className="drill-title">{item.title}</h2>
      <Markdown text={item.prompt} />

      {mrUrl && (
        <p>
          <a href={mrUrl} target="_blank" rel="noreferrer">
            Open the MR in GitLab ↗
          </a>
        </p>
      )}

      {item.code && (
        <pre className={`code-block ${item.kind === "bug" ? "clickable" : ""}`}>
          {codeLines.map((l, i) => {
            const n = i + 1;
            const picked = lines.has(n);
            const cls = [
              "code-line",
              picked ? "picked" : "",
              result && bugSet.has(n) ? "is-bug" : "",
              result && picked && !bugSet.has(n) ? "false-pos" : "",
            ].join(" ");
            return (
              <div
                key={n}
                className={cls}
                onClick={() => {
                  if (item.kind !== "bug" || result) return;
                  setLines((s) => {
                    const x = new Set(s);
                    if (x.has(n)) x.delete(n);
                    else x.add(n);
                    return x;
                  });
                }}
              >
                <span className="ln">{n}</span>
                <span>{l || " "}</span>
              </div>
            );
          })}
        </pre>
      )}

      {item.options && (
        <div className="options">
          {order.map((oi, slot) => {
            const isPicked = choice === oi;
            const isAnswer = result && result.reveal.answer === oi;
            const cls = [
              "option",
              isPicked ? "picked" : "",
              isAnswer ? "right" : "",
              result && isPicked && !isAnswer ? "wrong" : "",
            ].join(" ");
            return (
              <button
                key={oi}
                className={cls}
                disabled={!!result}
                onClick={() => {
                  setChoice(oi);
                  if (item.kind === "mcq") submit({ choice: oi });
                }}
              >
                <span className="opt-key">{slot + 1}</span>
                <span>{item.options![oi]}</span>
              </button>
            );
          })}
        </div>
      )}

      {item.verify && (
        <>
          <h4>Verify</h4>
          <pre className="code-block">{item.verify}</pre>
        </>
      )}

      {!auto && (
        <>
          {!revealed && (item.kind === "short" || item.kind === "config") && (
            <textarea
              className="drill-draft"
              rows={item.kind === "config" ? 14 : 8}
              placeholder="Write it from memory. Not graded — it's for you to compare against the key."
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              autoFocus
            />
          )}
          {!revealed ? (
            <button onClick={reveal}>
              {item.kind === "review" || item.kind === "lab" ? "Done — show the key" : "Reveal model answer"}
            </button>
          ) : (
            <>
              {draft && (
                <>
                  <h4>Your answer</h4>
                  <pre className="code-block">{draft}</pre>
                </>
              )}
              {key?.model_answer && (
                <>
                  <h4>Model answer</h4>
                  <pre className="code-block">{key.model_answer}</pre>
                </>
              )}
              {key?.explain && <Markdown text={key.explain} />}
              <h4>Honest self-check — tick what you actually covered</h4>
              <div className="rubric">
                {(item.rubric ?? []).map((r, i) => (
                  <label key={i} className="rubric-row">
                    <input
                      type="checkbox"
                      disabled={!!result}
                      checked={checked.has(i)}
                      onChange={() =>
                        setChecked((s) => {
                          const x = new Set(s);
                          if (x.has(i)) x.delete(i);
                          else x.add(i);
                          return x;
                        })
                      }
                    />
                    <span>{r}</span>
                  </label>
                ))}
              </div>
            </>
          )}
        </>
      )}

      {item.kind === "decision" && item.rubric && !result && (
        <p className="small muted">A strong answer also covers: {item.rubric.join(" · ")}</p>
      )}

      {!result && (auto ? item.kind !== "mcq" : revealed) && (
        <button disabled={busy || (item.kind === "decision" && choice === null)} onClick={() => submit()}>
          Submit
        </button>
      )}

      {result && (
        <div className={`result ${result.clean ? "clean" : result.correct ? "ok" : "miss"}`}>
          <div className="result-head">
            <strong>{result.verdict}</strong>
            <span>
              {fmt(elapsed)} vs {fmt(item.target_sec)} · +{result.points} pts
              {result.total !== undefined && item.kind === "bug" &&
                ` · found ${result.found}/${result.total}` +
                  (result.false_positives ? `, ${result.false_positives} false positive(s)` : "")}
            </span>
          </div>
          {auto && result.reveal.explain && <Markdown text={result.reveal.explain} />}
        </div>
      )}

      <div className="drill-actions">
        <button className="ghost" onClick={onQuit}>
          End session
        </button>
        {result ? (
          <button onClick={onNext}>{pos === total ? "Finish" : "Next →"}</button>
        ) : (
          <button className="ghost" onClick={onNext} title="Skip without recording">
            Skip
          </button>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------- summary
function Summary(props: { done: Done[]; onRedo: () => void; onSpeed: () => void; onBack: () => void }) {
  const { done } = props;
  const correct = done.filter((d) => d.result.correct).length;
  const clean = done.filter((d) => d.result.clean).length;
  const points = done.reduce((a, d) => a + d.result.points, 0);
  const toRedo = done.filter((d) => d.result.state.redo);
  return (
    <div className="card">
      <h2>Session done</h2>
      <div className="grid">
        <Stat label="Correct" value={`${correct}/${done.length}`} />
        <Stat label="Clean (right + on time)" value={`${clean}`} />
        <Stat label="Points" value={`${points}`} />
        <Stat label="In redo queue" value={`${toRedo.length}`} />
      </div>
      {toRedo.length > 0 && (
        <>
          <h4>Coming back for you</h4>
          <ul>
            {toRedo.map((d) => (
              <li key={d.item.id}>
                {d.item.title} <span className="muted small">({d.item.skill}, {fmt(d.elapsed)} vs {fmt(d.item.target_sec)})</span>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="drill-actions">
        <button className="ghost" onClick={props.onBack}>
          Back
        </button>
        <button onClick={props.onSpeed}>⚡ Speed round</button>
        <button disabled={!toRedo.length} onClick={props.onRedo}>
          🔁 Redo now
        </button>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="stat">
      <div className="big-number">{value}</div>
      <div className="small muted">{label}</div>
    </div>
  );
}

// --------------------------------------------------------------------- stats
function StatsView({ onReset }: { onReset: () => void }) {
  const [s, setS] = useState<DrillStats | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = useCallback(() => {
    api.drillStats().then(setS).catch((e) => setErr(String(e)));
  }, []);
  useEffect(load, [load]);

  async function reset() {
    if (!window.confirm("Wipe all drill progress and restart the plan from day 1 today?")) return;
    await api.drillReset(false);
    load();
    onReset();
  }

  if (err) return <div className="card error">{err}</div>;
  if (!s) return <div className="card muted">Loading…</div>;
  return (
    <>
      <div className="grid">
        <Stat label={`Plan day (started ${s.started_on})`} value={`${s.today_day}`} />
        <Stat label="Streak (days)" value={`${s.streak_days}`} />
        <Stat label="Attempts" value={`${s.attempts}`} />
        <Stat label="Points" value={`${s.points}`} />
        <Stat label="Redo queue" value={`${s.redo_count}`} />
      </div>

      <div className="card">
        <h3>By skill</h3>
        <p className="small muted">
          Speed index = median (your time ÷ target) on correct answers. Under 1.0 means you're faster than target.
        </p>
        <table className="drill-table">
          <thead>
            <tr>
              <th>Skill</th>
              <th>Attempts</th>
              <th>Accuracy</th>
              <th>Speed index</th>
              <th>In redo</th>
            </tr>
          </thead>
          <tbody>
            {s.skills.map((k) => (
              <tr key={k.skill}>
                <td>{k.skill}</td>
                <td>{k.attempts}</td>
                <td className={k.accuracy < 0.7 ? "bad" : ""}>{Math.round(k.accuracy * 100)}%</td>
                <td className={k.speed_index !== null && k.speed_index > 1 ? "bad" : ""}>
                  {k.speed_index ?? "—"}
                </td>
                <td>{k.redo}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {s.slowest.length > 0 && (
        <div className="card">
          <h3>Slowest even when right</h3>
          <ul>
            {s.slowest.map((x) => (
              <li key={x.id}>
                {x.title} <span className="muted small">({x.skill}) best {x.best_ratio}× target</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="card">
        <h3>Daily log</h3>
        <table className="drill-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Attempts</th>
              <th>Correct</th>
              <th>Points</th>
            </tr>
          </thead>
          <tbody>
            {s.history.map((h) => (
              <tr key={h.date}>
                <td>{h.date}</td>
                <td>{h.attempts}</td>
                <td>{h.correct}</td>
                <td>{h.points}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="drill-actions">
          <a className="ghost-link" href="/api/drills/export.csv">
            Export CSV
          </a>
          <button className="ghost" onClick={reset}>
            Reset progress
          </button>
        </div>
      </div>
    </>
  );
}
