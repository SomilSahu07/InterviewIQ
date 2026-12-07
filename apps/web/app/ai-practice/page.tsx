"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import ChoiceQuestion from "../../components/ChoiceQuestion";
import styles from "../practice/python-grid/practice.module.css";

type Question = {
  id: string;
  topic: string;
  hint?: string;
  difficulty: string;
  prompt: string;
  code: string;
  choices: string[];
  correct: number;
  explanation: string;
};
type Reply = { provider: string; feedback: string; followup?: Question };
const endpoint = "/api/v1/practice/python-grid";
export default function Coach() {
  const [bank, setBank] = useState<Question[]>([]),
    [topic, setTopic] = useState("Python"),
    [round, setRound] = useState(0),
    [index, setIndex] = useState(0);
  const [picks, setPicks] = useState<Record<string, number>>({}),
    [reply, setReply] = useState<Reply>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  useEffect(() => {
    const ctrl = new AbortController();
    fetch(endpoint, { signal: ctrl.signal })
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then((d) => setBank(d.questions))
      .catch(() => {
        if (!ctrl.signal.aborted)
          setError("The quiz could not load. Refresh to retry.");
      });
    return () => ctrl.abort();
  }, []);
  const questions = bank.filter((q) => q.topic === topic),
    q = questions[index],
    score = questions.filter((item) => picks[item.id] === item.correct).length;
  const pending = useRef<AbortController | null>(null);
  const cache = useRef(new Map<string, Reply>());
  useEffect(() => () => pending.current?.abort(), []);
  function cancel() {
    pending.current?.abort();
    setBusy(false);
  }
  const reset = () => {
    cancel();
    setRound((r) => r + 1);
    setIndex(0);
    setPicks({});
    setReply(undefined);
    setError("");
  };
  async function ask(action: "hint" | "feedback" | "followup") {
    cancel();
    setError("");
    const key = JSON.stringify([q.id, action, picks[q.id]]);
    const saved = cache.current.get(key);
    if (saved) {
      setReply(saved);
      return;
    }
    const local: Reply = {
      provider: "Practice guide",
      feedback:
        action === "hint"
          ? q.hint || "Trace the question one step at a time."
          : q.explanation,
    };
    setReply(local);
    const ctrl = new AbortController();
    pending.current = ctrl;
    setBusy(true);
    try {
      const r = await fetch(endpoint + "/feedback", {
        method: "POST",
        signal: AbortSignal.any([ctrl.signal, AbortSignal.timeout(15000)]),
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question_id: q.id,
          action,
          choice: picks[q.id],
        }),
      });
      const d = await r.json();
      if (!r.ok)
        throw Error(typeof d.detail === "string" ? d.detail : "Please retry.");
      if (ctrl.signal.aborted) return;
      if (d.provider === "Google Gemini" && action !== "followup")
        cache.current.set(key, d);
      setReply(d);
    } catch {
      if (!ctrl.signal.aborted)
        setError(
          "Gemini is unavailable. You can keep practising with the guide or try again.",
        );
    } finally {
      if (!ctrl.signal.aborted) setBusy(false);
    }
  }
  return (
    <main className={styles.page}>
      <nav>
        <Link href="/">← InterviewIQ</Link>
      </nav>
      <h1>AI interview coach</h1>
      <p>Pick an answer, check your reasoning, and build your score.</p>
      {bank.length > 0 && (
        <label>
          Practice topic
          <select
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value);
              reset();
            }}
          >
            {Array.from(new Set(bank.map((x) => x.topic))).map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
      )}
      {q && (
        <article key={round + "-" + q.id}>
          <p className={styles.topic}>
            Question {index + 1} of {questions.length} · {q.difficulty} · Score{" "}
            {score}/{questions.length}
          </p>
          <progress
            value={Object.keys(picks).length}
            max={questions.length}
            aria-label="Quiz progress"
          />
          <h2>{q.prompt}</h2>
          {q.code && <pre>{q.code}</pre>}
          <ChoiceQuestion
            options={q.choices}
            correct={q.correct}
            explanation={q.explanation}
            onGrade={(i) => {
              cancel();
              setPicks((prev) => ({ ...prev, [q.id]: i }));
              setReply(undefined);
            }}
          />
          <div className={styles.tools}>
            {picks[q.id] === undefined ? (
              <button disabled={busy} onClick={() => ask("hint")}>
                Get a Gemini hint
              </button>
            ) : (
              <>
                <button disabled={busy} onClick={() => ask("feedback")}>
                  Explain my choice
                </button>
                <button disabled={busy} onClick={() => ask("followup")}>
                  Try a follow-up MCQ
                </button>
              </>
            )}
          </div>
          <small>
            Gemini tools use the practice question and selected option.
          </small>
          {busy && (
            <p role="status">
              Gemini is preparing a response. You can keep practising.
            </p>
          )}
          {reply && (
            <section aria-live="polite">
              <strong>{reply.provider}</strong>
              <p>{reply.feedback}</p>
              {reply.followup && (
                <>
                  <h2>{reply.followup.prompt}</h2>
                  <ChoiceQuestion
                    options={reply.followup.choices}
                    correct={reply.followup.correct}
                    explanation={reply.followup.explanation}
                  />
                </>
              )}
            </section>
          )}
          {picks[q.id] !== undefined && (
            <div>
              {index + 1 === questions.length ? (
                <>
                  <h2>
                    Round complete · {score}/{questions.length}
                  </h2>
                  <button onClick={reset}>Play again</button>
                </>
              ) : (
                <button
                  onClick={() => {
                    cancel();
                    setIndex(index + 1);
                    setReply(undefined);
                    setError("");
                  }}
                >
                  Next question →
                </button>
              )}
            </div>
          )}
        </article>
      )}
      {error && <p role="alert">{error}</p>}
    </main>
  );
}
