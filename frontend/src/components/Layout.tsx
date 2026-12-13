import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../api";

const links = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/drills", label: "Drills ⏱" },
  { to: "/chat", label: "Chat" },
  { to: "/goals", label: "Goals" },
  { to: "/calendar", label: "Calendar" },
  { to: "/feed", label: "Feed" },
  { to: "/growth", label: "Growth" },
  { to: "/flashcards", label: "Flashcards" },
  { to: "/quizzes", label: "Quizzes" },
  { to: "/jobs", label: "Jobs" },
  { to: "/settings", label: "Settings" },
];

export default function Layout() {
  const [unreadTotal, setUnreadTotal] = useState(0);

  useEffect(() => {
    let alive = true;
    const tick = () =>
      api
        .getInbox()
        .then((res) => {
          if (alive)
            setUnreadTotal(
              Object.values(res.unread).reduce((a, b) => a + b, 0)
            );
        })
        .catch(() => {});
    tick();
    const id = setInterval(tick, 30000);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">Dev<span>LockIn</span></div>
        <nav>
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.end}
              className={({ isActive }) => (isActive ? "nav active" : "nav")}
            >
              {l.label}
              {l.to === "/chat" && unreadTotal > 0 && (
                <span className="badge nav-badge">{unreadTotal}</span>
              )}
            </NavLink>
          ))}
        </nav>
        <div className="tagline">Lock in. Become elite.</div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
