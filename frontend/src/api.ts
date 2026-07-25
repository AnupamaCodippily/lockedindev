// Thin API client. Uses same-origin /api (Vite proxies to the backend in dev).

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export interface HealthResponse {
  status: string;
  model_configured: boolean;
  provider: string;
  model: string;
  database: { available: boolean; error: string | null };
  embeddings: { available: boolean | null; model: string; error: string | null };
}

export interface SettingsView {
  provider: string;
  model: string;
  max_tokens: number;
  system_prompt: string;
  api_key_set: boolean;
  api_key_hint: string;
}

export interface Goal {
  id: number;
  domain: string;
  detail: string;
  priority: number;
}

export type AgentId = "coach" | "professor";

export interface CalendarEvent {
  id: number;
  title: string;
  description: string;
  starts_at: string;
  ends_at: string | null;
  kind: string;
  created_by: string;
}

export const api = {
  health: () => req<HealthResponse>("/health"),

  getSettings: () => req<SettingsView>("/settings"),
  saveSettings: (patch: Partial<SettingsView> & { api_key?: string }) =>
    req<SettingsView>("/settings", {
      method: "PUT",
      body: JSON.stringify(patch),
    }),

  chat: (
    messages: { role: string; content: string }[],
    agent: AgentId = "coach",
    model?: string
  ) =>
    req<{ reply: string }>("/chat", {
      method: "POST",
      body: JSON.stringify({ messages, agent, model }),
    }),

  listGoals: () => req<{ goals: Goal[]; backend: string }>("/goals"),
  addGoal: (goal: { domain: string; detail: string; priority: number }) =>
    req<{ goal: Goal; backend: string }>("/goals", {
      method: "POST",
      body: JSON.stringify(goal),
    }),
  deleteGoal: (id: number) =>
    req<{ deleted: number }>(`/goals/${id}`, { method: "DELETE" }),

  listEvents: () =>
    req<{ events: CalendarEvent[]; backend: string }>("/calendar"),
  addEvent: (event: {
    title: string;
    starts_at: string;
    kind: string;
    description?: string;
    ends_at?: string | null;
  }) =>
    req<{ event: CalendarEvent }>("/calendar", {
      method: "POST",
      body: JSON.stringify({ ...event, created_by: "user" }),
    }),
  deleteEvent: (id: number) =>
    req<{ deleted: number }>(`/calendar/${id}`, { method: "DELETE" }),
};
