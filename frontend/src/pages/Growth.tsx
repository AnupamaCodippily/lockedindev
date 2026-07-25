import { useEffect, useState } from "react";
import { Knowledge, api } from "../api";

const CATEGORY_LABEL: Record<string, string> = {
  jargon: "Jargon",
  insight: "Insight",
  state: "State",
  focus: "Focus",
};

export default function Growth() {
  const [k, setK] = useState<Knowledge | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      setK(await api.getKnowledge());
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function removeInterest(id: number) {
    await api.deleteInterest(id);
    load();
  }

  if (error) return <div className="card error">{error}</div>;
  if (!k) return <div>Loading…</div>;

  const lessons = k.lessons.filter((l) => l.category !== "focus");

  return (
    <div>
      <h1>Growth</h1>
      <p className="muted">
        What the agents have learned about you, captured automatically as you chat.
      </p>

      <div className="card focus-card">
        <div className="muted small">Currently working on</div>
        <div className="focus-text">
          {k.focus ? k.focus.content : "Nothing recorded yet — start a chat."}
        </div>
      </div>

      <h3>Interests {k.interests.length > 0 && <span className="muted">({k.interests.length})</span>}</h3>
      {k.interests.length === 0 ? (
        <p className="muted">No interests captured yet.</p>
      ) : (
        <div className="chips">
          {k.interests.map((i) => (
            <span key={i.id} className="chip interest" title={i.note}>
              {i.name}
              <button className="chip-x" onClick={() => removeInterest(i.id)}>
                ×
              </button>
            </span>
          ))}
        </div>
      )}

      <h3>Lessons & jargon</h3>
      {lessons.length === 0 ? (
        <p className="muted">Nothing logged yet.</p>
      ) : (
        <div className="lessons">
          {lessons.map((l) => (
            <div key={l.id} className="card lesson-row">
              <span className={`pill cat-${l.category}`}>
                {CATEGORY_LABEL[l.category] ?? l.category}
              </span>
              <div className="lesson-body">
                {l.content}
                {l.tech && <span className="muted small"> · {l.tech}</span>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
