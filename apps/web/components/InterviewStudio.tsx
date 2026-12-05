"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import {
  AudioLines,
  Clock,
  Download,
  History,
  SlidersHorizontal,
} from "lucide-react";
import VoiceAnswer from "./VoiceAnswer";
import { api } from "./api";
import "./interview.css";

interface Question {
  id: string;
  prompt: string;
  choices?: string[];
  category: string;
  difficulty: string;
  source_ids?: string[];
  source_evidence?: string;
  generation_provider?: string;
  reason: string;
}
interface Feedback {
  score: number;
  dimensions: Record<string, number>;
  weights: Record<string, number>;
  confidence: string;
  strengths: string[];
  weaknesses: string[];
  missing_concepts: string[];
  evidence: string[];
  suggestions: string[];
  model_answer: string;
  provider: string;
  limitation: string | null;
  rubric_version: string;
  model: string;
  prompt_version: string;
}
interface Turn {
  question: Question;
  answer: string;
  evaluation: Feedback;
  speech?: {
    duration_seconds: number;
    approximate_wpm: number;
    fillers: Record<string, number>;
    repeated_phrases: string[];
    long_sentences: string[];
  };
}
interface Session {
  id: number;
  role: string;
  type: string;
  mode: string;
  status: string;
  count: number;
  created_at: string;
  deadline: string;
  score: number | null;
  history: Turn[];
  current: Question | null;
}

const list = "/workspace?section=interviews";
const roles = [
  "Software Engineer",
  "Python Developer",
  "Java Developer",
  "Web Developer",
  "Data Analyst",
  "Data Scientist",
  "AI/ML Engineer",
];
const errorText = (e: unknown) =>
  e instanceof Error ? e.message : "Please try again.";

function Options({
  label,
  name,
  items,
  change,
}: {
  label: string;
  name: string;
  items: string[];
  change?: (v: string) => void;
}) {
  return (
    <label>
      {label}
      <select name={name} onChange={(e) => change?.(e.target.value)}>
        {items.map((item) => (
          <option key={item}>{item}</option>
        ))}
      </select>
    </label>
  );
}

function Setup() {
  const router = useRouter();
  const [history, setHistory] = useState<Session[]>();
  const [type, setType] = useState("Technical");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Session[]>("/interviews")
      .then(setHistory)
      .catch((e) => setError(errorText(e)));
  }, []);

  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError("");
    try {
      const s = await api<Session>("/interviews", "POST", {
        ...data,
        count: Number(data.count),
        duration: Number(data.duration),
        allow_ai: data.allow_ai === "on",
      });
      router.push(list + "&id=" + s.id);
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  }

  return (
    <>
      <form className="wsbox" onSubmit={start}>
        <h2>
          <SlidersHorizontal />
          New interview
        </h2>
        <div className="iv-fields">
          <Options name="role" label="Job role" items={roles} />
          <Options
            name="type"
            label="Interview type"
            change={setType}
            items={["Technical", "HR", "Behavioral", "Resume-Based", "Mixed"]}
          />
          <Options
            name="difficulty"
            label="Starting difficulty"
            items={["Beginner", "Intermediate", "Advanced"]}
          />
          <Options
            key={type}
            name="source"
            label="Question source"
            items={
              type === "Resume-Based"
                ? ["Resume"]
                : ["Question bank", "Resume", "Job description", "Combined"]
            }
          />
          <input type="hidden" name="mode" value="MCQ" />
          <label>
            Number of questions
            <input
              type="number"
              min="1"
              max="12"
              name="count"
              required
              defaultValue="5"
            />
          </label>
          <label>
            Duration (minutes)
            <input
              type="number"
              min="1"
              max="120"
              name="duration"
              required
              defaultValue="20"
            />
          </label>
        </div>
        <p className="iv-hint">
          Document sources use the latest saved analysis. The timer starts when
          you create the session and continues if you leave.
        </p>
        <label className="iv-consent">
          <input type="checkbox" name="allow_ai" />
          <span>
            Use OpenAI for question variations
            <small>
              When configured, OpenAI can rephrase questions using the selected evidence. Each answer is graded against the answer key.
            </small>
          </span>
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="iv-main" disabled={busy}>
          {busy ? "Preparing interview…" : "Start interview"}
        </button>
      </form>
      <section className="wsbox">
        <h2>
          <History />
          Interview history
        </h2>
        {history?.map((s) => (
          <Link key={s.id} className="listrow" href={list + "&id=" + s.id}>
            <span>
              <strong>
                {s.role} · {s.type}
              </strong>
              <small>
                {new Date(s.created_at).toLocaleString()} ·{" "}
                {s.status.replaceAll("_", " ").toLowerCase()}
              </small>
            </span>
            <b>
              {s.status === "IN_PROGRESS"
                ? "Resume"
                : s.score === null
                  ? "Review"
                  : s.score + "/100"}
            </b>
          </Link>
        ))}
        {history?.length === 0 && (
          <p className="iv-hint">
            Your sessions and downloadable reports will appear here.
          </p>
        )}
        {!history && !error && <p role="status">Loading sessions…</p>}
      </section>
    </>
  );
}

function Notes({ label, items }: { label: string; items: string[] }) {
  return items.length ? (
    <div>
      <strong>{label}</strong>
      <ul>
        {items.map((entry, i) => (
          <li key={i}>{entry}</li>
        ))}
      </ul>
    </div>
  ) : null;
}

function Review({
  turn,
  number,
  expanded,
}: {
  turn: Turn;
  number: number;
  expanded: boolean;
}) {
  const { question, answer, speech, evaluation: e } = turn;
  return (
    <details className="wsbox iv-review" open={expanded}>
      <summary>
        Question {number} · {question.category} · {e.score}/100
      </summary>
      <h3>{question.prompt}</h3>
      {question.source_evidence && (
        <small>Source evidence · {question.source_evidence}</small>
      )}
      <strong>Your answer</strong>
      <p>{answer}</p>
      <div className="iv-note">
        {e.provider} · {e.confidence} evaluation confidence
        {e.limitation && <small>{e.limitation}</small>}
      </div>
      <div className="iv-split">
        <div>
          <strong>Rubric breakdown</strong>
          {Object.entries(e.dimensions).map(([dimension, score]) => (
            <div key={dimension} className="scorerow">
              <span>
                {dimension.replaceAll("_", " ")} ({e.weights[dimension]}%)
              </span>
              <progress aria-label={dimension} max={100} value={score} />
              <b>{score}</b>
            </div>
          ))}
        </div>
        <div className="grid gap-3">
          <Notes
            label="Evidence from your answer"
            items={e.evidence.map((q) => "“" + q + "”")}
          />
          <Notes label="Strengths" items={e.strengths} />
          <Notes label="Weaknesses" items={e.weaknesses} />
          <Notes label="Missing concepts" items={e.missing_concepts} />
          <Notes label="Try next" items={e.suggestions} />
        </div>
      </div>
      <strong>Example answer</strong>
      <p>{e.model_answer}</p>
      {speech && (
        <div className="iv-note">
          <strong>Speech estimates</strong>
          <p>
            {speech.duration_seconds}s recorded · about {speech.approximate_wpm}{" "}
            words/min
          </p>
          <p>
            Filler counts ·{" "}
            {Object.entries(speech.fillers)
              .map(([word, n]) => word + " " + n)
              .join(" · ")}
          </p>
          <Notes label="Repeated phrases" items={speech.repeated_phrases} />
          <Notes
            label="Try splitting these sentences"
            items={speech.long_sentences}
          />
          <small>
            Counts depend on the submitted transcript and browser recording
            duration.
          </small>
        </div>
      )}
      <small>
        {e.model} · Rubric {e.rubric_version} · Prompt {e.prompt_version}
      </small>
    </details>
  );
}

function Timer({ deadline }: { deadline: string }) {
  const [remaining, setRemaining] = useState<number>();
  useEffect(() => {
    const update = () =>
      setRemaining(
        Math.max(0, Math.ceil((Date.parse(deadline) - Date.now()) / 1000)),
      );
    const timer = setInterval(update, 500);
    update();
    return () => clearInterval(timer);
  }, [deadline]);
  return (
    <span role="timer">
      <Clock size={16} />
      {remaining === undefined
        ? "…"
        : Math.floor(remaining / 60) +
          ":" +
          String(remaining % 60).padStart(2, "0")}
    </span>
  );
}

function Live({
  session,
  question,
  update,
}: {
  session: Session;
  question: Question;
  update: (v: Session) => void;
}) {
  const draft =
    "iq-draft:" + session.id + ":" + session.created_at + ":" + question.id;
  const [answer, setAnswer] = useState(() => {
    try {
      return sessionStorage.getItem(draft) || "";
    } catch {
      return "";
    }
  });
  function changeAnswer(text: string) {
    setAnswer(text);
    try {
      sessionStorage.setItem(draft, text);
    } catch {
      /* Storage may be disabled by the browser. */
    }
  }
  const [duration, setDuration] = useState<number>();
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState("");
  const path = "/interviews/" + session.id;

  useEffect(() => {
    if (busy) return;
    let active = true;
    const timer = setTimeout(
      () => {
        api<Session>(path)
          .then((s) => {
            if (active) update(s);
          })
          .catch((e) => {
            if (active) setError(errorText(e));
          });
      },
      Math.max(0, Date.parse(session.deadline) - Date.now()) + 500,
    );
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [session.deadline, path, busy, update]);

  async function action(name: string, body?: unknown) {
    setBusy(true);
    setError("");
    try {
      const next = await api<Session>(path + "/" + name, "POST", body);
      try {
        sessionStorage.removeItem(draft);
      } catch {
        /* Storage is optional. */
      }
      update(next);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="wsbox">
      <div className="iv-head">
        <span>
          <AudioLines size={17} />
          Question {session.history.length + 1} of {session.count}
        </span>
        <Timer deadline={session.deadline} />
      </div>
      <div className="iv-prompt">
        <span>
          {question.category} · {question.difficulty}
        </span>
        <h3 aria-live="polite">{question.prompt}</h3>
        <details>
          <summary>Why this question?</summary>
          <p>{question.reason}</p>
          {question.source_evidence && <p>{question.source_evidence}</p>}
          {!!question.source_ids?.length && (
            <p>Source IDs · {question.source_ids.join(", ")}</p>
          )}
          {question.generation_provider && (
            <p>{question.generation_provider}</p>
          )}
        </details>
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          action("answers", {
            question_id: question.id,
            answer,
            duration_seconds: duration,
          });
        }}
      >
        <fieldset disabled={busy}>
          {session.mode === "Voice" && (
            <VoiceAnswer
              onBusy={setRecording}
              onTranscript={(text, seconds) => {
                changeAnswer(text);
                setDuration(seconds);
              }}
            />
          )}
          {question.choices ? (
            <fieldset>
              <legend>Choose the best answer</legend>
              {question.choices.map((option) => (
                <label className="iv-consent" key={option}>
                  <input
                    type="radio"
                    name="choice"
                    checked={answer === option}
                    onChange={() => changeAnswer(option)}
                  />
                  <span>{option}</span>
                </label>
              ))}
            </fieldset>
          ) : (
            <label>
              Your answer
              <textarea
                rows={6}
                required
                maxLength={12000}
                value={answer}
                onChange={(event) => {
                  changeAnswer(event.target.value);
                  if (!event.target.value.trim()) setDuration(undefined);
                }}
              />
            </label>
          )}
          {duration !== undefined && (
            <small>
              Speech estimates will use this transcript and{" "}
              {duration.toFixed(1)} seconds of audio.{" "}
              <button type="button" onClick={() => setDuration(undefined)}>
                Use text only
              </button>
            </small>
          )}
          {error && (
            <p role="alert">
              {error}{" "}
              <button type="button" onClick={() => location.reload()}>
                Reload session
              </button>
            </p>
          )}
          <div className="iv-buttons">
            <button className="iv-main" disabled={recording || !answer.trim()}>
              {busy ? "Processing…" : "Submit answer"}
            </button>
            {session.history.length > 0 && (
              <button
                type="button"
                disabled={recording}
                onClick={() => {
                  if (confirm("Finish now using the submitted answers?"))
                    action("finish");
                }}
              >
                Finish interview
              </button>
            )}
            <button
              type="button"
              disabled={recording}
              onClick={() => {
                if (
                  confirm(
                    "Abandon this interview? You cannot resume it afterwards.",
                  )
                )
                  action("abandon");
              }}
            >
              Abandon interview
            </button>
          </div>
        </fieldset>
      </form>
    </section>
  );
}

function Interview({ id }: { id: number }) {
  const [session, setSession] = useState<Session>();
  const [error, setError] = useState("");
  useEffect(() => {
    api<Session>("/interviews/" + id)
      .then(setSession)
      .catch((e) => setError(errorText(e)));
  }, [id]);
  return (
    <>
      <Link className="wslink" href={list}>
        All interviews
      </Link>
      {error && <p role="alert">{error}</p>}
      {!session && !error && <p role="status">Loading interview…</p>}
      {session && (
        <>
          <div className="iv-head">
            <strong>
              {session.role} · {session.type}
            </strong>
            <span>{new Date(session.created_at).toLocaleDateString()}</span>
          </div>
          {session.current && session.status === "IN_PROGRESS" ? (
            <Live
              key={session.current.id}
              session={session}
              question={session.current}
              update={setSession}
            />
          ) : (
            <section className="wstage">
              <div>
                <h2>Interview {session.status.toLowerCase()}</h2>
                <p>
                  {session.history.length} answers submitted
                  {session.score !== null &&
                    " · Practice score " + session.score + "/100"}
                </p>
                <a
                  className="wsprimary"
                  href={"/api/v1/interviews/" + id + "/report"}
                  download
                >
                  <Download size={16} />
                  Download report
                </a>
              </div>
            </section>
          )}
          {session.history.length > 0 && (
            <p className="iv-hint">
              Automated practice feedback. Each score weights the rubric
              dimensions shown below. The session score averages your scored
              answers.
            </p>
          )}
          {session.history.map((turn, i) => (
            <Review
              key={i}
              number={i + 1}
              turn={turn}
              expanded={i === session.history.length - 1}
            />
          ))}
        </>
      )}
    </>
  );
}

export default function InterviewStudio({ initialId }: { initialId?: number }) {
  return (
    <div className="iv">
      {initialId ? <Interview key={initialId} id={initialId} /> : <Setup />}
    </div>
  );
}
