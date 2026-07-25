import { useEffect, useRef, useState } from "react";
import { AgentId, InboxMessage, JobKind, api } from "../api";
import Markdown from "../components/Markdown";

interface Msg {
  role: "user" | "assistant";
  content: string;
  ts?: number;
}

interface AgentDef {
  id: AgentId;
  label: string;
  emoji: string;
  color: string;
  blurb: string;
  proactive?: boolean; // can be asked to generate a new message
}

const AGENTS: AgentDef[] = [
  { id: "coach", label: "Coach", emoji: "🧭", color: "#e07a4b", blurb: "Blunt mentor. Cuts your AI-reliance." },
  { id: "professor", label: "Professor", emoji: "🎓", color: "#58a6ff", blurb: "Papers, notes & source explainer." },
  { id: "davey", label: "Davey", emoji: "🤓", color: "#3fb950", blurb: "Nerdy friend. Riffs on shared news." },
  { id: "juno", label: "Juno", emoji: "🐣", color: "#d29922", blurb: "Junior dev — review their code.", proactive: true },
  { id: "drake", label: "Drake", emoji: "🐉", color: "#a371f7", blurb: "Principal — architectural challenges.", proactive: true },
];

const storageKey = (agent: AgentId) => `devlockin.chat.${agent}`;
const LEGACY_COACH_KEY = "devlockin.chat.history";
const MERGED_KEY = "devlockin.inbox.merged";

function loadHistory(agent: AgentId): Msg[] {
  try {
    const raw = localStorage.getItem(storageKey(agent));
    const current = raw ? (JSON.parse(raw) as Msg[]) : [];
    if (current.length > 0) return current;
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

function loadMerged(): Set<number> {
  try {
    return new Set(JSON.parse(localStorage.getItem(MERGED_KEY) || "[]"));
  } catch {
    return new Set();
  }
}

function saveMerged(ids: Set<number>) {
  localStorage.setItem(MERGED_KEY, JSON.stringify([...ids]));
}

function fmtTime(ts?: number): string {
  if (!ts) return "";
  return new Date(ts).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

export default function Chat() {
  const [agent, setAgent] = useState<AgentId>("coach");
  const [messages, setMessages] = useState<Msg[]>(() => loadHistory("coach"));
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [genBusy, setGenBusy] = useState(false);
  const [unread, setUnread] = useState<Record<string, number>>({});
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const agentRef = useRef(agent);
  const toastTimer = useRef<number | undefined>(undefined);

  function flashToast(msg: string) {
    setToast(msg);
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 4500);
  }

  async function enqueue(kind: JobKind) {
    if (messages.length === 0) {
      flashToast("Nothing here to export yet.");
      return;
    }
    try {
      const res = await api.enqueueJob(
        kind,
        agent,
        messages.map(({ role, content }) => ({ role, content }))
      );
      flashToast(
        res.job.status === "done"
          ? res.job.result || "Done."
          : "Queued — run it from the Jobs page."
      );
    } catch (e) {
      flashToast(String(e));
    }
  }

  useEffect(() => {
    agentRef.current = agent;
  }, [agent]);

  useEffect(() => {
    setMessages(loadHistory(agent));
    setError(null);
  }, [agent]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages, busy]);

  // Merge proactive messages from the inbox into each agent's history.
  async function pollInbox() {
    let res: { messages: InboxMessage[]; unread: Record<string, number> };
    try {
      res = await api.getInbox();
    } catch {
      return;
    }
    setUnread(res.unread);
    const merged = loadMerged();
    const byAgent: Record<string, InboxMessage[]> = {};
    for (const m of res.messages) {
      if (!merged.has(m.id)) (byAgent[m.agent] ??= []).push(m);
    }
    let changed = false;
    let currentChanged = false;
    for (const [ag, msgs] of Object.entries(byAgent)) {
      const hist = loadHistory(ag as AgentId);
      const appended: Msg[] = [
        ...hist,
        ...msgs.map((m) => ({
          role: "assistant" as const,
          content: m.content,
          ts: Date.parse(m.created_at) || Date.now(),
        })),
      ];
      saveHistory(ag as AgentId, appended);
      msgs.forEach((m) => merged.add(m.id));
      changed = true;
      if (ag === agentRef.current) currentChanged = true;
    }
    if (changed) saveMerged(merged);
    if (currentChanged) setMessages(loadHistory(agentRef.current));
  }

  useEffect(() => {
    pollInbox();
    const id = setInterval(pollInbox, 25000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function selectAgent(a: AgentId) {
    setAgent(a);
    await pollInbox();
    setMessages(loadHistory(a));
    try {
      const res = await api.markInboxRead(a);
      setUnread(res.unread);
    } catch {
      /* ignore */
    }
  }

  function commit(msgs: Msg[]) {
    setMessages(msgs);
    saveHistory(agent, msgs);
  }

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setError(null);
    const next: Msg[] = [...messages, { role: "user", content: text, ts: Date.now() }];
    commit(next);
    setInput("");
    setBusy(true);
    try {
      const { reply } = await api.chat(
        next.map(({ role, content }) => ({ role, content })),
        agent
      );
      commit([...next, { role: "assistant", content: reply, ts: Date.now() }]);
    } catch (e) {
      setError(String(e));
      commit(next);
    } finally {
      setBusy(false);
    }
  }

  async function generate() {
    if (genBusy) return;
    setGenBusy(true);
    setError(null);
    try {
      await api.generateAgent(agent);
      await pollInbox();
      setMessages(loadHistory(agent));
      const res = await api.markInboxRead(agent);
      setUnread(res.unread);
    } catch (e) {
      setError(String(e));
    } finally {
      setGenBusy(false);
    }
  }

  const current = AGENTS.find((a) => a.id === agent)!;

  const Avatar = ({ a }: { a: AgentDef }) => (
    <span className="avatar" style={{ background: a.color }}>
      {a.emoji}
    </span>
  );

  return (
    <div className="slack">
      <div className="slack-channels">
        <div className="channels-title">Agents</div>
        {AGENTS.map((a) => (
          <button
            key={a.id}
            className={a.id === agent ? "channel active" : "channel"}
            onClick={() => selectAgent(a.id)}
          >
            <Avatar a={a} />
            <span className="channel-name">{a.label}</span>
            {unread[a.id] > 0 && <span className="badge">{unread[a.id]}</span>}
          </button>
        ))}
      </div>

      <div className="slack-main">
        <div className="slack-topbar">
          <div className="topbar-title">
            <Avatar a={current} />
            <div>
              <strong>{current.label}</strong>
              <div className="muted small">{current.blurb}</div>
            </div>
          </div>
          <div className="topbar-actions">
            {(agent === "drake" || agent === "professor") && (
              <button
                className="ghost"
                title="Export this conversation to flashcards"
                onClick={() => enqueue("export_flashcards")}
              >
                → Flashcards
              </button>
            )}
            {agent === "professor" && (
              <button
                className="ghost"
                title="Export this conversation to a quiz"
                onClick={() => enqueue("export_quiz")}
              >
                → Quiz
              </button>
            )}
            {agent === "drake" && (
              <button
                className="icon"
                title="Summarize this conversation into your interests"
                onClick={() => enqueue("summarize_interests")}
              >
                💡
              </button>
            )}
            {current.proactive && (
              <button className="ghost" onClick={generate} disabled={genBusy}>
                {genBusy
                  ? "…"
                  : current.id === "drake"
                  ? "New challenge"
                  : "New snippet"}
              </button>
            )}
            {messages.length > 0 && (
              <button className="ghost" onClick={() => commit([])}>
                Clear
              </button>
            )}
          </div>
        </div>

        <div className="slack-messages" ref={scrollRef}>
          {messages.length === 0 && (
            <p className="muted intro">{introFor(agent)}</p>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`msg-row ${m.role}`}>
              {m.role === "user" ? (
                <span className="avatar user-avatar">🧑‍💻</span>
              ) : (
                <Avatar a={current} />
              )}
              <div className="msg-body">
                <div className="msg-head">
                  <span className="msg-who">
                    {m.role === "user" ? "You" : current.label}
                  </span>
                  {m.ts && <span className="msg-time">{fmtTime(m.ts)}</span>}
                </div>
                {m.role === "assistant" ? (
                  <Markdown text={m.content} />
                ) : (
                  <div className="text">{m.content}</div>
                )}
              </div>
            </div>
          ))}
          {busy && (
            <div className="msg-row">
              <Avatar a={current} />
              <div className="msg-body">
                <div className="msg-head">
                  <span className="msg-who">{current.label}</span>
                </div>
                <div className="text muted">typing…</div>
              </div>
            </div>
          )}
        </div>

        {toast && <div className="card success slack-error">{toast}</div>}
        {error && <div className="card error slack-error">{error}</div>}

        <div className="slack-composer">
          <textarea
            value={input}
            placeholder={`Message ${current.label}…  (Enter to send, Shift+Enter for newline)`}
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
    </div>
  );
}

function introFor(agent: AgentId): string {
  switch (agent) {
    case "professor":
      return "Name a topic or paste a source (paper, notes, repo). The Professor explains it and points you deeper.";
    case "davey":
      return "Share news items from your Feed, or just talk shop. Davey riffs on what you're studying.";
    case "juno":
      return "Juno brings you code to review. Hit 'New snippet' or wait for one to land, then give feedback.";
    case "drake":
      return "Drake sends one architectural challenge a day. Hit 'New challenge' for more, or answer what's in your inbox.";
    default:
      return "Ask anything. Your coach is here to reduce your AI-reliance, not feed it.";
  }
}
