import { useEffect, useState } from "react";
import { api, SettingsView } from "../api";

const CLAUDE_MODELS = ["claude-opus-4-8", "claude-sonnet-5", "claude-haiku-4-5"];

const ROLES: { key: string; label: string; help: string }[] = [
  { key: "default", label: "Default", help: "Fallback for any role not set below." },
  { key: "agents", label: "Chat agents", help: "Coach, Professor, Davey, Juno, Drake." },
  { key: "search", label: "Web search (Feed)", help: "High volume — keep it cheap." },
  { key: "summaries", label: "Summaries", help: "Future summarization jobs." },
];

export default function Settings() {
  const [view, setView] = useState<SettingsView | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [models, setModels] = useState<Record<string, string>>({});
  const [maxTokens, setMaxTokens] = useState(4096);
  const [batching, setBatching] = useState(true);
  const [systemPrompt, setSystemPrompt] = useState("");
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function apply(v: SettingsView) {
    setView(v);
    setModels(v.models);
    setMaxTokens(v.max_tokens);
    setBatching(v.batching);
    setSystemPrompt(v.system_prompt);
  }

  useEffect(() => {
    api.getSettings().then(apply).catch((e) => setError(String(e)));
  }, []);

  function setRole(role: string, value: string) {
    setModels((m) => ({ ...m, [role]: value }));
  }

  async function save() {
    setError(null);
    setSaved(false);
    try {
      const patch: any = {
        provider: "claude",
        models,
        max_tokens: maxTokens,
        batching,
        system_prompt: systemPrompt,
      };
      if (apiKey.trim()) patch.api_key = apiKey.trim();
      const v = await api.saveSettings(patch);
      apply(v);
      setApiKey("");
      setSaved(true);
    } catch (e) {
      setError(String(e));
    }
  }

  if (!view) return <div>Loading…</div>;

  return (
    <div>
      <h1>Settings</h1>
      <p className="muted">Bring your own model. Your key is stored locally, never committed.</p>

      {error && <div className="card error">{error}</div>}
      {saved && <div className="card success">Saved.</div>}

      <div className="card">
        <label>Provider</label>
        <input value="Claude (Anthropic)" disabled />

        <label>
          API key{" "}
          {view.api_key_set && (
            <span className="muted">(saved: {view.api_key_hint})</span>
          )}
        </label>
        <input
          type="password"
          placeholder={view.api_key_set ? "•••••• (leave blank to keep)" : "sk-ant-..."}
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
        />

        <label>Max tokens</label>
        <input
          type="number"
          value={maxTokens}
          onChange={(e) => setMaxTokens(Number(e.target.value))}
        />

        <label className="toggle-row">
          <input
            type="checkbox"
            checked={batching}
            onChange={(e) => setBatching(e.target.checked)}
          />
          <span>
            Batch heavy jobs
            <span className="muted small"> — queue exports/summaries instead of running them instantly (control token spend from the Job Queue)</span>
          </span>
        </label>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Models by role</h3>
        <p className="muted small">
          Pick a model per job. Cheap models (Haiku) are the sensible default for
          high-volume roles like web search.
        </p>
        {ROLES.map((r) => (
          <div key={r.key} className="model-role">
            <div>
              <label style={{ margin: 0 }}>{r.label}</label>
              <div className="muted small">{r.help}</div>
            </div>
            <select
              value={models[r.key] ?? ""}
              onChange={(e) => setRole(r.key, e.target.value)}
            >
              {CLAUDE_MODELS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        ))}
      </div>

      <div className="card">
        <label>Coach system prompt (persona)</label>
        <textarea
          rows={5}
          value={systemPrompt}
          onChange={(e) => setSystemPrompt(e.target.value)}
        />
        <p className="muted small">
          Only the Coach uses this. Professor, Davey, Juno, and Drake have built-in personas.
        </p>
      </div>

      <button onClick={save}>Save settings</button>
    </div>
  );
}
