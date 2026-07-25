import { useEffect, useState } from "react";
import { CalendarEvent, api } from "../api";

const KINDS = ["reminder", "meeting", "sync", "session", "task"];

function fmtDay(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "Unscheduled";
  return d.toLocaleDateString(undefined, {
    weekday: "long",
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function fmtTime(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

export default function Calendar() {
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [backend, setBackend] = useState("");
  const [title, setTitle] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [kind, setKind] = useState("reminder");
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const res = await api.listEvents();
      setEvents(res.events);
      setBackend(res.backend);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function add() {
    if (!title.trim() || !startsAt) {
      setError("Title and start time are required.");
      return;
    }
    try {
      await api.addEvent({ title, starts_at: startsAt, kind });
      setTitle("");
      setStartsAt("");
      setKind("reminder");
      setError(null);
      load();
    } catch (e) {
      setError(String(e));
    }
  }

  async function remove(id: number) {
    await api.deleteEvent(id);
    load();
  }

  // Group by day for an agenda view.
  const groups: Record<string, CalendarEvent[]> = {};
  for (const ev of events) {
    const day = fmtDay(ev.starts_at);
    (groups[day] ??= []).push(ev);
  }

  return (
    <div>
      <h1>Calendar</h1>
      <p className="muted">
        Reminders, meetings, and sync-ups. The Coach and Professor can schedule here too.
        Storage: <code>{backend || "…"}</code>
      </p>

      {error && <div className="card error">{error}</div>}

      <div className="card form-row cal-form">
        <input
          placeholder="What?"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <input
          type="datetime-local"
          value={startsAt}
          onChange={(e) => setStartsAt(e.target.value)}
        />
        <select value={kind} onChange={(e) => setKind(e.target.value)}>
          {KINDS.map((k) => (
            <option key={k} value={k}>
              {k}
            </option>
          ))}
        </select>
        <button onClick={add}>Add</button>
      </div>

      {events.length === 0 && <p className="muted">Nothing scheduled yet.</p>}

      {Object.entries(groups).map(([day, evs]) => (
        <div key={day} className="agenda-day">
          <h3>{day}</h3>
          {evs.map((ev) => (
            <div key={ev.id} className="card event">
              <div className="event-time">{fmtTime(ev.starts_at)}</div>
              <span className={`pill kind-${ev.kind}`}>{ev.kind}</span>
              <div className="event-body">
                <strong>{ev.title}</strong>
                {ev.description && <div className="muted small">{ev.description}</div>}
                {ev.created_by && ev.created_by !== "user" && (
                  <div className="muted small">scheduled by {ev.created_by}</div>
                )}
              </div>
              <button className="ghost" onClick={() => remove(ev.id)}>
                Remove
              </button>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
