import { useEffect, useState } from "react";
import { api, Goal } from "../api";

export default function Goals() {
  const [goals, setGoals] = useState<Goal[]>([]);
  const [backend, setBackend] = useState("");
  const [domain, setDomain] = useState("");
  const [detail, setDetail] = useState("");
  const [priority, setPriority] = useState(3);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const res = await api.listGoals();
      setGoals(res.goals);
      setBackend(res.backend);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function add() {
    if (!domain.trim()) return;
    try {
      await api.addGoal({ domain, detail, priority });
      setDomain("");
      setDetail("");
      setPriority(3);
      load();
    } catch (e) {
      setError(String(e));
    }
  }

  async function remove(id: number) {
    await api.deleteGoal(id);
    load();
  }

  return (
    <div>
      <h1>Goals</h1>
      <p className="muted">
        The domains you want to become elite in. Storage: <code>{backend || "…"}</code>
      </p>

      {error && <div className="card error">{error}</div>}

      <div className="card form-row">
        <input
          placeholder="Domain (e.g. Distributed systems)"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
        />
        <input
          placeholder="Detail (optional)"
          value={detail}
          onChange={(e) => setDetail(e.target.value)}
        />
        <select value={priority} onChange={(e) => setPriority(Number(e.target.value))}>
          <option value={1}>P1 — top focus</option>
          <option value={2}>P2</option>
          <option value={3}>P3</option>
          <option value={4}>P4</option>
          <option value={5}>P5 — someday</option>
        </select>
        <button onClick={add}>Add</button>
      </div>

      <div className="goals-list">
        {goals.length === 0 && <p className="muted">No goals yet. Add your first focus area.</p>}
        {goals.map((g) => (
          <div key={g.id} className="card goal">
            <span className={`pill p${g.priority}`}>P{g.priority}</span>
            <div className="goal-body">
              <strong>{g.domain}</strong>
              {g.detail && <div className="muted">{g.detail}</div>}
            </div>
            <button className="ghost" onClick={() => remove(g.id)}>Remove</button>
          </div>
        ))}
      </div>
    </div>
  );
}
