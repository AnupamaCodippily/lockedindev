import { useEffect, useState } from "react";
import { AttemptResult, QuizDetail, QuizSummary, api } from "../api";

export default function Quizzes() {
  const [quizzes, setQuizzes] = useState<QuizSummary[]>([]);
  const [active, setActive] = useState<QuizDetail | null>(null);
  const [answers, setAnswers] = useState<(number | null)[]>([]);
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadList() {
    try {
      const res = await api.listQuizzes();
      setQuizzes(res.quizzes);
    } catch (e) {
      setError(String(e));
    }
  }

  useEffect(() => {
    loadList();
  }, []);

  async function take(id: number) {
    setError(null);
    setResult(null);
    try {
      const quiz = await api.getQuiz(id);
      setActive(quiz);
      setAnswers(new Array(quiz.questions.length).fill(null));
    } catch (e) {
      setError(String(e));
    }
  }

  function choose(qi: number, oi: number) {
    setAnswers((a) => {
      const n = [...a];
      n[qi] = oi;
      return n;
    });
  }

  async function submit() {
    if (!active) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.attemptQuiz(active.id, answers);
      setResult(res);
      loadList();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  function backToList() {
    setActive(null);
    setResult(null);
    setAnswers([]);
  }

  async function remove(id: number) {
    await api.deleteQuiz(id);
    loadList();
  }

  // ---- List view ----
  if (!active) {
    return (
      <div>
        <h1>Quizzes</h1>
        <p className="muted">
          Tests set by the Professor (or exported from a chat). Wrong answers become
          flashcards automatically.
        </p>
        {error && <div className="card error">{error}</div>}
        {quizzes.length === 0 && (
          <p className="muted">
            No quizzes yet. Ask the Professor to test you, or export a chat to a quiz.
          </p>
        )}
        <div className="quiz-list">
          {quizzes.map((q) => (
            <div key={q.id} className="card quiz-item">
              <div className="quiz-meta">
                <strong>{q.title}</strong>
                <div className="muted small">
                  {q.question_count} question{q.question_count === 1 ? "" : "s"}
                  {q.attempt_count > 0 && ` · ${q.attempt_count} attempt${q.attempt_count === 1 ? "" : "s"}`}
                  {q.best_pct != null && ` · best ${q.best_pct}%`}
                </div>
              </div>
              <button onClick={() => take(q.id)} disabled={q.question_count === 0}>
                Take
              </button>
              <button className="ghost" onClick={() => remove(q.id)}>
                ✕
              </button>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // ---- Result view ----
  if (result) {
    return (
      <div>
        <div className="page-head">
          <h1>{active.title}</h1>
          <button className="ghost" onClick={backToList}>
            ← All quizzes
          </button>
        </div>
        <div className={`card score-card ${result.score === result.total ? "perfect" : ""}`}>
          <div className="score-big">
            {result.score} / {result.total}
          </div>
          <div className="muted">
            {Math.round((result.score / Math.max(1, result.total)) * 100)}% ·{" "}
            {result.cards_created > 0
              ? `${result.cards_created} flashcard${result.cards_created === 1 ? "" : "s"} created from your misses`
              : "no misses — nothing to drill"}
          </div>
        </div>
        {result.results.map((r, i) => (
          <div key={i} className={`card result-q ${r.correct ? "ok" : "bad"}`}>
            <div className="result-head">
              <span className={r.correct ? "tick" : "cross"}>{r.correct ? "✓" : "✗"}</span>
              <strong>{r.question}</strong>
            </div>
            <div className="result-options">
              {r.options.map((opt, oi) => {
                const isCorrect = oi === r.correct_index;
                const isYours = oi === r.your_index;
                const cls = isCorrect
                  ? "opt correct"
                  : isYours
                  ? "opt wrong"
                  : "opt";
                return (
                  <div key={oi} className={cls}>
                    {opt}
                    {isCorrect && <span className="tag">correct</span>}
                    {isYours && !isCorrect && <span className="tag">your answer</span>}
                  </div>
                );
              })}
            </div>
            {r.explanation && <div className="muted small result-expl">{r.explanation}</div>}
          </div>
        ))}
        <div className="topbar-actions">
          <button onClick={() => take(active.id)}>Retake</button>
          <button className="ghost" onClick={backToList}>
            Back to quizzes
          </button>
        </div>
      </div>
    );
  }

  // ---- Take view ----
  const answered = answers.filter((a) => a !== null).length;
  return (
    <div>
      <div className="page-head">
        <h1>{active.title}</h1>
        <button className="ghost" onClick={backToList}>
          ← All quizzes
        </button>
      </div>
      {error && <div className="card error">{error}</div>}
      {active.questions.map((q, qi) => (
        <div key={q.id} className="card">
          <div className="q-text">
            {qi + 1}. {q.question}
          </div>
          <div className="q-options">
            {q.options.map((opt, oi) => (
              <label key={oi} className={`q-option ${answers[qi] === oi ? "picked" : ""}`}>
                <input
                  type="radio"
                  name={`q${qi}`}
                  checked={answers[qi] === oi}
                  onChange={() => choose(qi, oi)}
                />
                <span>{opt}</span>
              </label>
            ))}
          </div>
        </div>
      ))}
      <div className="topbar-actions">
        <span className="muted small">
          {answered}/{active.questions.length} answered
        </span>
        <button onClick={submit} disabled={busy || answered === 0}>
          {busy ? "Scoring…" : "Submit"}
        </button>
      </div>
    </div>
  );
}
