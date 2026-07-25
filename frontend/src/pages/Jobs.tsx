import { useEffect, useState } from "react";
import { Job, api } from "../api";

const STATUS_LABEL: Record<string, string> = {
  pending: "Pending",
  running: "Running…",
  done: "Done",
  error: "Error",
};

export default function Jobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const res = await api.listJobs();
      setJobs(res.jobs);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 4000); // watch running -> done
    return () => clearInterval(id);
  }, []);

  const pending = jobs.filter((j) => j.status === "pending");

  function toggle(id: number) {
    setSelected((s) => {
      const n = new Set(s);
      n.has(id) ? n.delete(id) : n.add(id);
      return n;
    });
  }

  function toggleAll() {
    setSelected((s) =>
      s.size === pending.length ? new Set() : new Set(pending.map((j) => j.id))
    );
  }

  async function run(ids: number[]) {
    if (ids.length === 0) return;
    try {
      const res = await api.runJobs(ids);
      setJobs(res.jobs);
      setSelected(new Set());
    } catch (e) {
      setError(String(e));
    }
  }

  async function remove(id: number) {
    await api.deleteJob(id);
    load();
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Job Queue</h1>
          <p className="muted">
            Heavy / token-spending work is queued here (when batching is on). Tick the
            ones you want and run them.
          </p>
        </div>
        <div className="topbar-actions">
          <button className="ghost" onClick={toggleAll} disabled={pending.length === 0}>
            {selected.size === pending.length && pending.length > 0
              ? "Clear selection"
              : "Select all pending"}
          </button>
          <button onClick={() => run([...selected])} disabled={selected.size === 0}>
            Run selected ({selected.size})
          </button>
        </div>
      </div>

      {error && <div className="card error">{error}</div>}

      {jobs.length === 0 && (
        <p className="muted">
          No jobs yet. Use the export / 💡 buttons in Chat to queue work.
        </p>
      )}

      <div className="jobs-list">
        {jobs.map((j) => (
          <div key={j.id} className={`card job status-${j.status}`}>
            <input
              type="checkbox"
              disabled={j.status !== "pending"}
              checked={selected.has(j.id)}
              onChange={() => toggle(j.id)}
            />
            <div className="job-body">
              <div className="job-label">{j.label || j.kind}</div>
              <div className="muted small">
                {(j.result || j.error) && (
                  <span className={j.error ? "job-err" : ""}>
                    {j.error || j.result}
                  </span>
                )}
              </div>
            </div>
            <span className={`pill jobstatus-${j.status}`}>
              {STATUS_LABEL[j.status] ?? j.status}
            </span>
            <button className="ghost" onClick={() => remove(j.id)}>
              ✕
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
