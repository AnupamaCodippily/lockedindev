import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, HealthResponse } from "../api";

export default function Dashboard() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch((e) => setError(String(e)));
  }, []);

  return (
    <div>
      <h1>Dashboard</h1>
      <p className="muted">
        Everything runs locally. Set up your model in Settings, then start in Chat.
      </p>

      {error && <div className="card error">Backend unreachable: {error}</div>}

      {health && (
        <div className="grid">
          <StatusCard
            title="Model provider"
            ok={health.model_configured}
            good={`${health.provider} · ${health.model}`}
            bad="No API key — add one in Settings"
            action={<Link to="/settings">Configure →</Link>}
          />
          <StatusCard
            title="Database (Postgres)"
            ok={health.database.available}
            good="Connected · pgvector ready"
            bad={health.database.error ?? "Not running — start Docker"}
          />
          <StatusCard
            title="Local embeddings"
            ok={!!health.embeddings.available}
            good={health.embeddings.model}
            bad={health.embeddings.error ?? "Not installed yet (optional)"}
          />
        </div>
      )}

      <div className="card">
        <h3>Next steps</h3>
        <ol>
          <li>Open <Link to="/settings">Settings</Link> and paste your Claude API key.</li>
          <li>Head to <Link to="/chat">Chat</Link> and talk to your coach.</li>
          <li>Add the domains you want to master in <Link to="/goals">Goals</Link>.</li>
        </ol>
      </div>
    </div>
  );
}

function StatusCard(props: {
  title: string;
  ok: boolean;
  good: string;
  bad: string;
  action?: React.ReactNode;
}) {
  return (
    <div className={`card status ${props.ok ? "ok" : "warn"}`}>
      <div className="status-dot" />
      <div>
        <h4>{props.title}</h4>
        <p>{props.ok ? props.good : props.bad}</p>
        {!props.ok && props.action}
      </div>
    </div>
  );
}
