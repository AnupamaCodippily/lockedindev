import { useEffect, useState } from "react";
import { FeedItem, api } from "../api";

export default function Feed() {
  const [items, setItems] = useState<FeedItem[]>([]);
  const [techs, setTechs] = useState<string[]>([]);
  const [filter, setFilter] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const res = await api.listFeed();
      setItems(res.items);
      setTechs(res.technologies);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function refresh() {
    setBusy(true);
    setError(null);
    setNote(null);
    try {
      const res = await api.refreshFeed(filter || undefined);
      setNote(
        `Added ${res.added} new item${res.added === 1 ? "" : "s"}.` +
          (res.errors.length ? ` (${res.errors.length} search error(s))` : "")
      );
      if (res.errors.length) setError(res.errors.join("\n"));
      load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function react(item: FeedItem, reaction: "like" | "dislike") {
    const next = item.reaction === reaction ? null : reaction;
    await api.reactFeed(item.id, next);
    setItems((xs) => xs.map((x) => (x.id === item.id ? { ...x, reaction: next } : x)));
  }

  async function share(item: FeedItem) {
    await api.shareFeed(item.id);
    setItems((xs) =>
      xs.map((x) => (x.id === item.id ? { ...x, shared_to: "davey" } : x))
    );
  }

  const shown = filter ? items.filter((i) => i.technology === filter) : items;

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Feed</h1>
          <p className="muted">
            Latest news, releases, and postmortems for what you're studying. Links
            only — no AI summaries.
          </p>
        </div>
        <button onClick={refresh} disabled={busy}>
          {busy ? "Scraping…" : filter ? `Refresh ${filter}` : "Refresh all"}
        </button>
      </div>

      <div className="chips">
        <button
          className={filter === "" ? "chip active" : "chip"}
          onClick={() => setFilter("")}
        >
          All
        </button>
        {techs.map((t) => (
          <button
            key={t}
            className={filter === t ? "chip active" : "chip"}
            onClick={() => setFilter(t)}
          >
            {t}
          </button>
        ))}
      </div>

      {note && <div className="card success">{note}</div>}
      {error && <div className="card error">{error}</div>}

      {shown.length === 0 && (
        <p className="muted">
          {techs.length === 0
            ? "No interests yet — chat about a technology or add a goal, then hit Refresh."
            : "No items yet. Hit Refresh to scrape the latest."}
        </p>
      )}

      <div className="feed-list">
        {shown.map((item) => (
          <div
            key={item.id}
            className={`card feed-item${item.reaction === "dislike" ? " dimmed" : ""}`}
          >
            <div className="feed-main">
              <div className="feed-meta">
                <span className="pill">{item.technology}</span>
                {item.source && <span className="muted small">{item.source}</span>}
                {item.published_hint && (
                  <span className="muted small">· {item.published_hint}</span>
                )}
                {item.shared_to === "davey" && (
                  <span className="shared-badge">shared to 🤓</span>
                )}
              </div>
              <a href={item.url} target="_blank" rel="noopener noreferrer" className="feed-title">
                {item.title}
              </a>
              {item.preview && <div className="muted feed-preview">{item.preview}</div>}
            </div>
            <div className="feed-actions">
              <button
                className={item.reaction === "like" ? "icon on" : "icon"}
                title="Like — prefer sources like this"
                onClick={() => react(item, "like")}
              >
                👍
              </button>
              <button
                className={item.reaction === "dislike" ? "icon on" : "icon"}
                title="Dislike — avoid sources like this"
                onClick={() => react(item, "dislike")}
              >
                👎
              </button>
              <button
                className="icon"
                title="Share to Davey's nerdslist"
                disabled={item.shared_to === "davey"}
                onClick={() => share(item)}
              >
                🤓
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
