import { useEffect, useState } from "react";
import { api, SettingsView } from "../api";

const CLAUDE_MODELS = [
  "claude-opus-4-8",
  "claude-sonnet-5",
  "claude-haiku-4-5",
];

export default function Settings() {
  const [view, setView] = useState<SettingsView | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("claude-opus-4-8");
  const [maxTokens, setMaxTokens] = useState(4096);
  const [systemPrompt, setSystemPrompt] = useState("");
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function apply(v: SettingsView) {
    setView(v);
    setModel(v.model);
    setMaxTokens(v.max_tokens);
    setSystemPrompt(v.system_prompt);
  }

  useEffect(() => {
    api.getSettings().then(apply).catch((e) => setError(String(e)));
  }, []);

  async function save() {
    setError(null);
    setSaved(false);
    try {
      const patch: Partial<SettingsView> & { api_key?: string } = {
        provider: "claude",
        model,
        max_tokens: maxTokens,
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

        <label>Model</label>
        <select value={model} onChange={(e) => setModel(e.target.value)}>
          {CLAUDE_MODELS.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
        </select>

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

        <label>System prompt (your coach's persona)</label>
        <textarea
          rows={5}
          value={systemPrompt}
          onChange={(e) => setSystemPrompt(e.target.value)}
        />

        <button onClick={save}>Save settings</button>
      </div>
    </div>
  );
}
