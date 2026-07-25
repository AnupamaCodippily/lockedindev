import { useEffect, useState } from "react";
import { AgentId, api } from "../api";
import Markdown from "../components/Markdown";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

const AGENTS: { id: AgentId; label: string; blurb: string }[] = [
  { id: "coach", label: "Coach", blurb: "Blunt mentor. Reduces your AI-reliance." },
  { id: "professor", label: "Professor", blurb: "Recommends papers & explains sources." },
];

const storageKey = (agent: AgentId) => `devlockin.chat.${agent}`;

// Pre-per-agent builds stored a single history here — it was the Coach's.
const LEGACY_COACH_KEY = "devlockin.chat.history";

function loadHistory(agent: AgentId): Msg[] {
  try {
    const raw = localStorage.getItem(storageKey(agent));
    const current = raw ? (JSON.parse(raw) as Msg[]) : [];
    if (current.length > 0) return current;

    // Backward compatibility: if the Coach has no per-agent history yet, adopt
    // the old single-history store. Non-destructive — the legacy key is left
    // in place as a backup.
    if (agent === "coach") {
      const legacyRaw = localStorage.getItem(LEGACY_COACH_KEY);
      const legacy = legacyRaw ? (JSON.parse(legacyRaw) as Msg[]) : [];
      if (legacy.length > 0) {
        localStorage.setItem(storageKey("coach"), legacyRaw!);
        return legacy;
      }
    }
    return current;
  } catch {
    return [];
  }
}

function saveHistory(agent: AgentId, msgs: Msg[]) {
  localStorage.setItem(storageKey(agent), JSON.stringify(msgs));
}

export default function Chat() {
  const [agent, setAgent] = useState<AgentId>("coach");
  const [messages, setMessages] = useState<Msg[]>(() => loadHistory("coach"));
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load the selected agent's history when switching agents.
  useEffect(() => {
    setMessages(loadHistory(agent));
    setError(null);
  }, [agent]);

  function commit(msgs: Msg[]) {
    setMessages(msgs);
    saveHistory(agent, msgs);
  }

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setError(null);
    const next: Msg[] = [...messages, { role: "user", content: text }];
    commit(next);
    setInput("");
    setBusy(true);
    try {
      const { reply } = await api.chat(next, agent);
      commit([...next, { role: "assistant", content: reply }]);
    } catch (e) {
      setError(String(e));
      commit(next);
    } finally {
      setBusy(false);
    }
  }

  const current = AGENTS.find((a) => a.id === agent)!;

  return (
    <div className="chat">
      <div className="chat-header">
        <div>
          <h1>{current.label}</h1>
          <p className="muted small">{current.blurb}</p>
        </div>
        <div className="chat-controls">
          <div className="agent-switch">
            {AGENTS.map((a) => (
              <button
                key={a.id}
                className={a.id === agent ? "seg active" : "seg"}
                onClick={() => setAgent(a.id)}
              >
                {a.label}
              </button>
            ))}
          </div>
          {messages.length > 0 && (
            <button className="ghost" onClick={() => commit([])}>
              Clear
            </button>
          )}
        </div>
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <p className="muted">
            {agent === "professor"
              ? "Name a topic or paste a source (paper, notes, repo). The Professor will explain it and recommend where to go deeper."
              : "Ask anything. Your coach is here to reduce your AI-reliance, not feed it."}
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            <div className="who">{m.role === "user" ? "You" : current.label}</div>
            {m.role === "assistant" ? (
              <Markdown text={m.content} />
            ) : (
              <div className="text">{m.content}</div>
            )}
          </div>
        ))}
        {busy && (
          <div className="bubble assistant">
            <div className="who">{current.label}</div>
            <div className="text muted">Thinking…</div>
          </div>
        )}
      </div>

      {error && <div className="card error">{error}</div>}

      <div className="composer">
        <textarea
          value={input}
          placeholder="Type your message… (Enter to send, Shift+Enter for newline)"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send();
            }
          }}
        />
        <button onClick={send} disabled={busy}>
          Send
        </button>
      </div>
    </div>
  );
}
