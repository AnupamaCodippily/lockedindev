import { useEffect, useState } from "react";
import { Flashcard, FlashStats, Rating, api } from "../api";

const RATINGS: { key: Rating; label: string; cls: string }[] = [
  { key: "again", label: "Again", cls: "r-again" },
  { key: "hard", label: "Hard", cls: "r-hard" },
  { key: "good", label: "Good", cls: "r-good" },
  { key: "easy", label: "Easy", cls: "r-easy" },
];

export default function Flashcards() {
  const [queue, setQueue] = useState<Flashcard[]>([]);
  const [revealed, setRevealed] = useState(false);
  const [stats, setStats] = useState<FlashStats | null>(null);
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [front, setFront] = useState("");
  const [back, setBack] = useState("");
  const [tech, setTech] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const [d, s, all] = await Promise.all([
        api.dueFlashcards(),
        api.flashStats(),
        api.listFlashcards(),
      ]);
      setQueue(d.cards);
      setStats(s);
      setCards(all.cards);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  const current = queue[0];

  async function rate(r: Rating) {
    if (!current) return;
    try {
      await api.reviewFlashcard(current.id, r);
    } catch (e) {
      setError(String(e));
      return;
    }
    setRevealed(false);
    const rest = queue.slice(1);
    setQueue(rest);
    // "again" cards fall due again today — reload when the session queue empties.
    if (rest.length === 0) {
      const d = await api.dueFlashcards();
      setQueue(d.cards);
    }
    api.flashStats().then(setStats).catch(() => {});
  }

  async function addCard() {
    if (!front.trim() || !back.trim()) return;
    try {
      await api.createFlashcard({ front, back, tech });
      setFront("");
      setBack("");
      setTech("");
      refresh();
    } catch (e) {
      setError(String(e));
    }
  }

  async function removeCard(id: number) {
    await api.deleteFlashcard(id);
    refresh();
  }

  const maxDay = Math.max(1, ...(stats?.history.map((h) => h.count) ?? [1]));

  return (
    <div>
      <h1>Flashcards</h1>
      <p className="muted">
        Spaced repetition. Cards come from your chats (Drake/Professor → Flashcards) or add
        your own.
      </p>

      {error && <div className="card error">{error}</div>}

      {stats && (
        <div className="stat-row">
          <Stat label="Cards" value={stats.total_cards} />
          <Stat label="Due now" value={stats.due} accent />
          <Stat label="Reviews" value={stats.total_reviews} />
          <Stat label="Accuracy" value={`${stats.accuracy}%`} />
        </div>
      )}

      <div className="card study">
        {current ? (
          <>
            <div className="study-tech">{current.tech || "untagged"}</div>
            <div className="study-front">{current.front}</div>
            {revealed ? (
              <>
                <hr />
                <div className="study-back">{current.back}</div>
                <div className="rate-row">
                  {RATINGS.map((r) => (
                    <button key={r.key} className={`rate ${r.cls}`} onClick={() => rate(r.key)}>
                      {r.label}
                    </button>
                  ))}
                </div>
              </>
            ) : (
              <button onClick={() => setRevealed(true)}>Show answer</button>
            )}
            <div className="muted small study-remaining">{queue.length} due in this session</div>
          </>
        ) : (
          <div className="muted">🎉 Nothing due right now. Add cards or export from a chat.</div>
        )}
      </div>

      {stats && (
        <div className="stat-cols">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Weaknesses</h3>
            {stats.weaknesses.length === 0 ? (
              <p className="muted small">Not enough reviews yet.</p>
            ) : (
              stats.weaknesses.map((w) => (
                <div key={w.tech} className="weak-row">
                  <span className="weak-tech">{w.tech}</span>
                  <div className="weak-bar">
                    <div className="weak-fill" style={{ width: `${w.accuracy}%` }} />
                  </div>
                  <span className="muted small">
                    {w.accuracy}% · {w.reviews}
                  </span>
                </div>
              ))
            )}
          </div>

          <div className="card">
            <h3 style={{ marginTop: 0 }}>Last 14 days</h3>
            <div className="history">
              {stats.history.map((h) => (
                <div key={h.date} className="hist-col" title={`${h.date}: ${h.count}`}>
                  <div
                    className="hist-bar"
                    style={{ height: `${(h.count / maxDay) * 100}%` }}
                  />
                </div>
              ))}
            </div>
            {stats.leeches.length > 0 && (
              <>
                <h4 className="muted">Trips you up most</h4>
                {stats.leeches.map((l) => (
                  <div key={l.id} className="small leech">
                    <span className="pill">{l.lapses}×</span> {l.front}
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      )}

      <div className="card form-row cal-form">
        <input placeholder="Front (question)" value={front} onChange={(e) => setFront(e.target.value)} />
        <input placeholder="Back (answer)" value={back} onChange={(e) => setBack(e.target.value)} />
        <input placeholder="Tech" value={tech} onChange={(e) => setTech(e.target.value)} />
        <button onClick={addCard}>Add card</button>
      </div>

      <h3>All cards ({cards.length})</h3>
      <div className="cards-list">
        {cards.map((c) => (
          <div key={c.id} className="card mini-card">
            <div className="mini-body">
              <strong>{c.front}</strong>
              <div className="muted small">{c.back}</div>
            </div>
            {c.tech && <span className="pill">{c.tech}</span>}
            <button className="ghost" onClick={() => removeCard(c.id)}>
              ✕
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

function Stat({ label, value, accent }: { label: string; value: number | string; accent?: boolean }) {
  return (
    <div className={`stat-tile${accent ? " accent" : ""}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}
