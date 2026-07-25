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
  models: Record<string, string>;
  max_tokens: number;
  batching: boolean;
  system_prompt: string;
  api_key_set: boolean;
  api_key_hint: string;
}

export interface InboxMessage {
  id: number;
  agent: string;
  content: string;
  read: boolean;
  created_at: string;
}

export interface Flashcard {
  id: number;
  front: string;
  back: string;
  tech: string;
  source: string;
  ease: number;
  interval: number;
  reps: number;
  lapses: number;
  due_at: string;
  last_reviewed: string | null;
}

export interface FlashStats {
  total_cards: number;
  due: number;
  total_reviews: number;
  accuracy: number;
  weaknesses: { tech: string; accuracy: number; reviews: number }[];
  history: { date: string; count: number }[];
  leeches: { id: number; front: string; lapses: number; tech: string }[];
}

export type Rating = "again" | "hard" | "good" | "easy";

export interface Job {
  id: number;
  kind: string;
  label: string;
  status: "pending" | "running" | "done" | "error";
  result: string;
  error: string;
  created_at: string;
  updated_at: string;
}

export type JobKind = "summarize_interests" | "export_flashcards" | "export_quiz";

export interface QuizSummary {
  id: number;
  title: string;
  source: string;
  question_count: number;
  attempt_count: number;
  best_pct: number | null;
}

export interface QuizQuestion {
  id: number;
  question: string;
  options: string[];
  answer_index: number;
  explanation: string;
}

export interface QuizDetail {
  id: number;
  title: string;
  questions: QuizQuestion[];
}

export interface AttemptResultItem {
  question: string;
  options: string[];
  your_index: number | null;
  correct_index: number;
  correct: boolean;
  explanation: string;
}

export interface AttemptResult {
  score: number;
  total: number;
  cards_created: number;
  results: AttemptResultItem[];
}

export interface Goal {
  id: number;
  domain: string;
  detail: string;
  priority: number;
}

export type AgentId = "coach" | "professor" | "davey" | "juno" | "drake";

export interface Interest {
  id: number;
  name: string;
  kind: string;
  source: string;
  note: string;
}

export interface Lesson {
  id: number;
  category: string;
  content: string;
  tech: string;
}

export interface Knowledge {
  focus: Lesson | null;
  interests: Interest[];
  lessons: Lesson[];
}

export interface FeedItem {
  id: number;
  technology: string;
  title: string;
  url: string;
  source: string;
  preview: string;
  published_hint: string;
  reaction: string | null;
  shared_to: string | null;
}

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

  getKnowledge: () => req<Knowledge>("/knowledge"),
  deleteInterest: (id: number) =>
    req<{ deleted: number }>(`/knowledge/interests/${id}`, { method: "DELETE" }),

  listFeed: (technology?: string) =>
    req<{ items: FeedItem[]; technologies: string[]; backend: string }>(
      "/feed" + (technology ? `?technology=${encodeURIComponent(technology)}` : "")
    ),
  refreshFeed: (technology?: string) =>
    req<{ added: number; items: FeedItem[]; errors: string[] }>("/feed/refresh", {
      method: "POST",
      body: JSON.stringify({ technology: technology ?? null }),
    }),
  reactFeed: (id: number, reaction: "like" | "dislike" | null) =>
    req<{ id: number; reaction: string | null }>(`/feed/${id}/react`, {
      method: "POST",
      body: JSON.stringify({ reaction }),
    }),
  shareFeed: (id: number) =>
    req<{ id: number; shared_to: string }>(`/feed/${id}/share`, { method: "POST" }),

  getInbox: () =>
    req<{ messages: InboxMessage[]; unread: Record<string, number> }>("/inbox"),
  markInboxRead: (agent?: string) =>
    req<{ unread: Record<string, number> }>("/inbox/read", {
      method: "POST",
      body: JSON.stringify({ agent: agent ?? null }),
    }),
  generateAgent: (agent: AgentId) =>
    req<{ created: number; messages: InboxMessage[]; unread: Record<string, number> }>(
      "/inbox/generate",
      { method: "POST", body: JSON.stringify({ agent }) }
    ),

  enqueueJob: (
    kind: JobKind,
    agent: AgentId,
    messages: { role: string; content: string }[]
  ) =>
    req<{ job: Job; jobs: Job[] }>("/jobs", {
      method: "POST",
      body: JSON.stringify({ kind, agent, messages }),
    }),
  listJobs: () => req<{ jobs: Job[] }>("/jobs"),
  runJobs: (ids: number[]) =>
    req<{ jobs: Job[] }>("/jobs/run", {
      method: "POST",
      body: JSON.stringify({ ids }),
    }),
  deleteJob: (id: number) =>
    req<{ deleted: number }>(`/jobs/${id}`, { method: "DELETE" }),

  listFlashcards: () => req<{ cards: Flashcard[] }>("/flashcards"),
  dueFlashcards: () => req<{ cards: Flashcard[] }>("/flashcards/due"),
  flashStats: () => req<FlashStats>("/flashcards/stats"),
  createFlashcard: (card: { front: string; back: string; tech?: string }) =>
    req<{ card: Flashcard }>("/flashcards", {
      method: "POST",
      body: JSON.stringify(card),
    }),
  reviewFlashcard: (id: number, rating: Rating) =>
    req<{ card: Flashcard }>(`/flashcards/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ rating }),
    }),
  deleteFlashcard: (id: number) =>
    req<{ deleted: number }>(`/flashcards/${id}`, { method: "DELETE" }),

  listQuizzes: () => req<{ quizzes: QuizSummary[] }>("/quizzes"),
  getQuiz: (id: number) => req<QuizDetail>(`/quizzes/${id}`),
  attemptQuiz: (id: number, answers: (number | null)[]) =>
    req<AttemptResult>(`/quizzes/${id}/attempt`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    }),
  deleteQuiz: (id: number) =>
    req<{ deleted: number }>(`/quizzes/${id}`, { method: "DELETE" }),
};
