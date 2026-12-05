"use client";

import ChoiceQuestion from "./ChoiceQuestion";
import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  ArrowDownToLine,
  BriefcaseBusiness,
  Code2,
  FileText,
  UploadCloud,
} from "lucide-react";
import css from "./practice.module.css";

type Section = "resumes" | "jobs" | "coding";
type Resume = {
  id: number;
  created_at: string;
  filename: string;
  analysis: {
    provider: string;
    gemini_tip?: string | null;
    completeness: number;
    formula: string;
    skills: { skill: string; evidence: string }[];
    suggestions: string[];
    weak_bullets: string[];
    sections: Record<string, string[]>;
    outcomes: string[];
    questions: { question: string; source: string }[];
    grammar_feedback: { evidence: string; suggestion: string }[];
  };
};
type Job = {
  id: number;
  title: string;
  resume_id: number;
  analysis: {
    score: number | null;
    formula: string;
    semantic_provider: string;
    gemini_tip?: string | null;
    requirements: {
      skill: string;
      importance: string;
      status: string;
      evidence: string;
      reason: string;
      source: string;
    }[];
    suggestions: string[];
    experience?: string[];
    responsibilities?: string[];
    qualifications?: string[];
  };
};
type Problem = {
  id: string;
  title: string;
  category: string;
  difficulty: string;
  statement: string;
  constraints: string;
  samples: { input: string; output: string }[];
  languages: string[];
  execution_available: boolean;
  solution: string;
  choices: string[];
};
type Submission = {
  id: number;
  problem_id: string;
  language: string;
  status: string;
  code: string;
  created_at: string;
  results: {
    case: number;
    status: string;
    diagnostics: string;
    time_seconds: string | null;
    memory_kb: number | null;
  }[];
  review: Record<string, string>;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch("/api/v1" + path, {
    cache: "no-store",
    ...init,
    headers: {
      ...(init?.method === "POST"
        ? { "Idempotency-Key": crypto.randomUUID() }
        : {}),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((e: { msg: string }) => e.msg).join(". ")
          : "Unable to complete this request.",
    );
  }
  return res.json();
}
function useRows<T>(path: string) {
  const [rows, setRows] = useState<T[]>([]);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    const ctrl = new AbortController();
    request<T[]>(path, { signal: ctrl.signal })
      .then((data) => {
        setRows(data);
        setLoaded(true);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) {
          setError(e.message);
          setLoaded(true);
        }
      });
    return () => ctrl.abort();
  }, [path]);
  return {
    rows,
    remove: (row: T) => setRows((old) => old.filter((r) => r !== row)),
    add: (row: T) => setRows((old) => [row, ...old]),
    error,
    loaded,
  };
}
function useSubmit() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(e: FormEvent, work: (form: FormData) => Promise<void>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget as HTMLFormElement);
    setBusy(true);
    setError("");
    try {
      await work(form);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to save.");
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run };
}
function Notice({ children }: { children: ReactNode }) {
  return children ? (
    <p role="alert" className={css.notice}>
      {children}
    </p>
  ) : null;
}
function Report({ url }: { url: string }) {
  return (
    <a className={css.report} href={"/api/v1" + url} download>
      <ArrowDownToLine size={16} /> Download PDF
    </a>
  );
}
function Bullets({ lines }: { lines?: string[] }) {
  return lines?.length ? (
    <ul>
      {lines.map((s, i) => (
        <li key={i}>{s}</li>
      ))}
    </ul>
  ) : null;
}
function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={css.card}>
      <h2>{title}</h2>
      {children}
    </section>
  );
}

function Resumes() {
  const { rows, add, remove, error, loaded } = useRows<Resume>("/resumes");
  const send = useSubmit();
  const [selected, setSelected] = useState(0);
  const active = rows.find((r) => r.id === selected) ?? rows[0];
  const analysis = active?.analysis;
  return (
    <>
      <Card title="Analyze a resume">
        <form
          className={css.form}
          onSubmit={(e) =>
            send.run(e, async (form) => {
              const row = await request<Resume>("/resumes", {
                method: "POST",
                body: form,
              });
              add(row);
              setSelected(row.id);
            })
          }
        >
          <label className={css.upload}>
            <UploadCloud />
            <span>Choose a PDF or Word document</span>
            <input required type="file" name="file" accept=".pdf,.docx" />
          </label>
          <p className={css.meta}>
            Gemini suggests edits using section checks and skill labels. Your
            document stays in the workspace.
          </p>
          <div>
            <button disabled={send.busy}>
              {send.busy ? "Reading document…" : "Analyze resume"}
            </button>
          </div>
        </form>
        <Notice>{send.error || error}</Notice>
      </Card>
      {!loaded && <p role="status">Loading resume history…</p>}
      {active && analysis && (
        <Card title="Your analysis">
          <div className={css.tools}>
            <label>
              Resume version
              <select
                value={active.id}
                onChange={(e) => setSelected(Number(e.target.value))}
              >
                {rows.map((r) => (
                  <option key={r.id} value={r.id}>
                    #{r.id} · {r.filename}
                  </option>
                ))}
              </select>
            </label>
            <Report url={`/resumes/${active.id}/report`} />
            <form
              onSubmit={(e) =>
                send.run(e, async () => {
                  if (
                    !window.confirm(
                      "Delete this resume version and its job comparisons? Previous interviews keep their evidence excerpts.",
                    )
                  )
                    return;
                  await request("/resumes/" + active.id, { method: "DELETE" });
                  remove(active);
                })
              }
            >
              <button disabled={send.busy}>Delete version</button>
            </form>
          </div>
          <div className={css.metric}>
            <b>{analysis.completeness}%</b>
            <div>
              <strong>Resume completeness</strong>
              <p>{analysis.formula}</p>
            </div>
          </div>
          <p className={css.meta}>{analysis.provider}</p>
          {analysis.gemini_tip && (
            <div className={css.evidence}>
              <strong>Gemini coaching</strong>
              <p>{analysis.gemini_tip}</p>
            </div>
          )}
          <h3>Skills and supporting evidence</h3>
          {analysis.skills.length ? (
            <div className={css.tiles}>
              {analysis.skills.map((s) => (
                <div key={s.skill}>
                  <strong>{s.skill}</strong>
                  <p>{s.evidence}</p>
                </div>
              ))}
            </div>
          ) : (
            <p>No recognized skills found.</p>
          )}
          <h3>Suggested revisions</h3>
          {analysis.suggestions.length ? (
            <Bullets lines={analysis.suggestions} />
          ) : (
            <p>No revisions flagged by the current checks.</p>
          )}
          {analysis.weak_bullets.length > 0 && (
            <details>
              <summary>Flagged bullet points</summary>
              <Bullets lines={analysis.weak_bullets} />
            </details>
          )}
          <details>
            <summary>Extracted sections and outcomes</summary>
            {Object.entries({
              ...analysis.sections,
              outcomes: analysis.outcomes,
            })
              .filter(([, lines]) => lines.length)
              .map(([k, lines]) => (
                <div key={k}>
                  <h4>{k}</h4>
                  <Bullets lines={lines} />
                </div>
              ))}
          </details>
          <details>
            <summary>
              Resume-based interview questions ({analysis.questions.length})
            </summary>
            {analysis.questions.map((q, i) => (
              <div key={i} className={css.evidence}>
                <strong>{q.question}</strong>
                <p>{q.source}</p>
                <ChoiceQuestion
                  legend="Which interview response best supports this claim?"
                  options={Array.from(
                    { length: 3 },
                    (_, j) =>
                      [
                        "Describe your contribution, the trade-off you considered and evidence of the outcome.",
                        "Claim the whole team’s result without identifying your contribution.",
                        "List unrelated tools instead of giving evidence for this example.",
                      ][(j + i) % 3],
                  )}
                  correct={(3 - (i % 3)) % 3}
                  explanation="Connect the cited evidence to a specific decision and an outcome you can support."
                />
              </div>
            ))}
          </details>
        </Card>
      )}
    </>
  );
}
function Jobs() {
  const resumes = useRows<Resume>("/resumes");
  const jobs = useRows<Job>("/jobs");
  const send = useSubmit();
  const [selected, setSelected] = useState(0),
    [upload, setUpload] = useState(false);
  const job = jobs.rows.find((j) => j.id === selected) ?? jobs.rows[0];
  return (
    <>
      <Card title="Compare a job description">
        {resumes.loaded && !resumes.rows.length ? (
          <p>
            Analyze a resume in the resume workspace to compare it with a target
            role.
          </p>
        ) : (
          <form
            className={css.form}
            onSubmit={(e) =>
              send.run(e, async (f) => {
                const row = upload
                  ? await request<Job>("/jobs/upload", {
                      method: "POST",
                      body: f,
                    })
                  : await request<Job>("/jobs", {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({
                        title: f.get("title"),
                        description: f.get("description"),
                        resume_id: Number(f.get("resume_id")),
                      }),
                    });
                jobs.add(row);
                setSelected(row.id);
              })
            }
          >
            <div className={css.tools}>
              <label>
                Resume
                <select name="resume_id" required>
                  {resumes.rows.map((r) => (
                    <option key={r.id} value={r.id}>
                      #{r.id} · {r.filename}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Job title (optional)
                <input
                  name="title"
                  maxLength={180}
                  placeholder="e.g. Graduate software engineer"
                />
              </label>
            </div>
            <label>
              Job description
              <select
                value={upload ? "file" : "text"}
                onChange={(e) => setUpload(e.target.value === "file")}
              >
                <option value="text">Paste text</option>
                <option value="file">Upload a file</option>
              </select>
            </label>
            {upload ? (
              <input
                aria-label="Job description file"
                type="file"
                accept=".pdf,.docx,.txt"
                name="file"
                required
              />
            ) : (
              <textarea
                aria-label="Job description text"
                name="description"
                rows={6}
                minLength={8}
                maxLength={64000}
                required
                placeholder="Paste the role, responsibilities and qualifications here…"
              />
            )}
            <p className={css.meta}>
              Gemini suggests a practice task from the matched skills and gaps.
            </p>
            <div>
              <button disabled={send.busy || !resumes.rows.length}>
                {send.busy ? "Comparing…" : "Compare requirements"}
              </button>
            </div>
          </form>
        )}
        <Notice>{send.error || jobs.error || resumes.error}</Notice>
      </Card>
      {job && (
        <Card title="Requirement coverage">
          <Report url={`/jobs/${job.id}/report`} />
          <label>
            Saved comparison
            <select
              value={job.id}
              onChange={(e) => setSelected(+e.target.value)}
            >
              {jobs.rows.map((j) => (
                <option key={j.id} value={j.id}>
                  #{j.id} · {j.title}
                </option>
              ))}
            </select>
          </label>
          <div className={css.metric}>
            <b>
              {job.analysis.score === null ? "—" : job.analysis.score + "%"}
            </b>
            <div>
              <strong>Document-to-job match</strong>
              <p>{job.analysis.formula}</p>
            </div>
          </div>
          <p className={css.meta}>{job.analysis.semantic_provider}</p>
          {job.analysis.gemini_tip && (
            <div className={css.evidence}>
              <strong>Gemini coaching</strong>
              <p>{job.analysis.gemini_tip}</p>
            </div>
          )}
          {job.analysis.requirements.map((r) => (
            <div key={r.skill} className={css.evidence}>
              <div className={css.line}>
                <strong>{r.skill}</strong>
                <span>
                  {r.importance} · {r.status}
                </span>
              </div>
              <p>{r.reason}</p>
              {r.evidence && <blockquote>{r.evidence}</blockquote>}
            </div>
          ))}
          {job.analysis.suggestions.length > 0 && (
            <>
              <h3>Learning and resume priorities</h3>
              <Bullets lines={job.analysis.suggestions} />
            </>
          )}
          {(["experience", "responsibilities", "qualifications"] as const).map(
            (k) =>
              job.analysis[k]?.length ? (
                <details key={k}>
                  <summary>{k}</summary>
                  <Bullets lines={job.analysis[k]} />
                </details>
              ) : null,
          )}
        </Card>
      )}
    </>
  );
}

const languageNames: Record<string, string> = {
  python: "Python",
  java: "Java",
  cpp: "C++",
};
function Editor({
  language,
  value,
  onChange,
}: {
  language: string;
  value: string;
  onChange: (s: string) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const initial = useRef(value),
    change = useRef(onChange);
  const [mode, setMode] = useState<"loading" | "ready" | "fallback">("loading");
  useEffect(() => {
    let stop = false,
      dispose: () => void = () => {};
    async function load() {
      const monaco = await import("monaco-editor/editor/editor.api.js");
      await Promise.all([
        import("monaco-editor/languages/definitions/python/register.js"),
        import("monaco-editor/languages/definitions/java/register.js"),
        import("monaco-editor/languages/definitions/cpp/register.js"),
      ]);
      if (stop || !host.current) return;
      const scope = self as typeof self & {
        MonacoEnvironment?: { getWorker: () => Worker };
      };
      scope.MonacoEnvironment ??= {
        getWorker: () =>
          new Worker(
            new URL("monaco-editor/editor/editor.worker.js", import.meta.url),
          ),
      };
      const editor = monaco.editor.create(host.current, {
        value: initial.current,
        language,
        automaticLayout: true,
        minimap: { enabled: false },
        theme: "vs-dark",
        fontSize: 14,
        tabSize: 4,
        ariaLabel: "Solution source code",
        scrollBeyondLastLine: false,
      });
      const model = editor.getModel();
      editor.onDidChangeModelContent(() => change.current(editor.getValue()));
      dispose = () => {
        editor.dispose();
        model?.dispose();
      };
      setMode("ready");
    }
    load().catch(() => {
      if (!stop) setMode("fallback");
    });
    return () => {
      stop = true;
      dispose();
    };
  }, [language]);
  return (
    <>
      {mode === "fallback" ? (
        <label>
          Code editor
          <textarea
            aria-label="Solution source code"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            rows={14}
          />
        </label>
      ) : (
        <div ref={host} className={css.editor} />
      )}
      {mode === "loading" && <small role="status">Loading code editor…</small>}
    </>
  );
}
function Solve({ p, add }: { p: Problem; add: (row: Submission) => void }) {
  const [language, setLanguage] = useState("python"),
    [drafts, setDrafts] = useState<Record<string, string>>({});
  const send = useSubmit();
  const code = drafts[language] ?? "";
  return (
    <Card title={p.title}>
      <p>{p.statement}</p>
      <ChoiceQuestion
        legend="Which solution meets the requirements?"
        options={p.choices}
        correct={p.choices.indexOf(p.solution)}
        explanation={p.solution}
      />
      <p className={css.meta}>{p.constraints}</p>
      {p.samples.map((s, i) => (
        <div key={i} className={css.samples}>
          <div>
            <strong>Sample input</strong>
            <pre>{s.input}</pre>
          </div>
          <div>
            <strong>Expected output</strong>
            <pre>{s.output}</pre>
          </div>
        </div>
      ))}
      <form
        className={css.form}
        onSubmit={(e) =>
          send.run(e, async (f) =>
            add(
              await request<Submission>("/coding/submissions", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  problem_id: p.id,
                  language,
                  code,
                  ai_review: f.has("ai_review"),
                }),
              }),
            ),
          )
        }
      >
        <label>
          Language
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
          >
            {p.languages.map((l) => (
              <option key={l} value={l}>
                {languageNames[l]}
              </option>
            ))}
          </select>
        </label>
        <Editor
          key={language}
          value={code}
          language={language}
          onChange={(s) => setDrafts((old) => ({ ...old, [language]: s }))}
        />
        <label className={css.check}>
          <input type="checkbox" name="ai_review" />
          Include a static code review from OpenAI
        </label>
        {!p.execution_available && (
          <p className={css.notice}>
            Execution unavailable. Your administrator can connect a sandboxed
            Judge0 runner. You can still practice in the editor and study the
            reference solution.
          </p>
        )}
        <div>
          <button
            disabled={!p.execution_available || send.busy || !code.trim()}
          >
            {send.busy ? "Running test cases…" : "Submit solution"}
          </button>
        </div>
      </form>
      <Notice>{send.error}</Notice>
      <details>
        <summary>Reference approach and complexity</summary>
        <p>{p.solution}</p>
      </details>
    </Card>
  );
}
function Coding() {
  const catalog = useRows<Problem>("/coding/problems"),
    history = useRows<Submission>("/coding/submissions");
  const [query, setQuery] = useState(""),
    [difficulty, setDifficulty] = useState(""),
    [selected, setSelected] = useState("");
  const filtered = catalog.rows.filter(
    (p) =>
      (p.title + " " + p.category)
        .toLowerCase()
        .includes(query.toLowerCase()) &&
      (!difficulty || p.difficulty === difficulty),
  );
  const problem = filtered.find((p) => p.id === selected) ?? filtered[0];
  return (
    <>
      <Card title="Problem library">
        <div className={css.tools}>
          <label>
            Search problems
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Title or topic"
            />
          </label>
          <label>
            Difficulty
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
            >
              <option value="">All levels</option>
              {Array.from(new Set(catalog.rows.map((p) => p.difficulty))).map(
                (d) => (
                  <option key={d}>{d}</option>
                ),
              )}
            </select>
          </label>
        </div>
        {filtered.length ? (
          <label>
            Problem
            <select
              value={problem.id}
              onChange={(e) => setSelected(e.target.value)}
            >
              {filtered.map((p) => (
                <option value={p.id} key={p.id}>
                  {p.title} · {p.category} · {p.difficulty}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <p>
            {catalog.loaded
              ? "No problems match your filters."
              : "Loading problems…"}
          </p>
        )}
        <Notice>{catalog.error || history.error}</Notice>
      </Card>
      {problem && <Solve key={problem.id} p={problem} add={history.add} />}
      <Card title="Submission history">
        {!history.rows.length ? (
          <p>
            {history.loaded
              ? "Your submitted solutions will appear here."
              : "Loading history…"}
          </p>
        ) : (
          history.rows.map((s) => (
            <details key={s.id}>
              <summary>
                {catalog.rows.find((p) => p.id === s.problem_id)?.title ??
                  s.problem_id}{" "}
                · {languageNames[s.language]} · {s.status}
              </summary>
              {s.results.map((r) => (
                <div key={r.case} className={css.evidence}>
                  <strong>
                    Case {r.case} · {r.status}
                  </strong>
                  <p>
                    {r.time_seconds != null && r.time_seconds + " s "}
                    {r.memory_kb != null && r.memory_kb + " KiB"}
                  </p>
                  {r.diagnostics && <pre>{r.diagnostics}</pre>}
                </div>
              ))}
              {Object.entries(s.review).map(([k, v]) => (
                <p key={k}>
                  <strong>{k}</strong> · {v}
                </p>
              ))}
              <pre>{s.code}</pre>
              <Report url={`/coding/submissions/${s.id}/report`} />
            </details>
          ))
        )}
      </Card>
    </>
  );
}
export default function Practice({ section }: { section: Section }) {
  const meta = {
    resumes: {
      icon: FileText,
      text: "Find the evidence behind your skills and prepare for questions about your projects.",
    },
    jobs: {
      icon: BriefcaseBusiness,
      text: "See how the evidence in your resume lines up with a target role.",
    },
    coding: {
      icon: Code2,
      text: "Work through programming problems and test your solutions in an isolated runner.",
    },
  }[section];
  return (
    <div className={css.wrap}>
      <div className={css.intro}>
        <meta.icon size={23} />
        <p>{meta.text}</p>
      </div>
      {section === "resumes" ? (
        <Resumes />
      ) : section === "jobs" ? (
        <Jobs />
      ) : (
        <Coding />
      )}
    </div>
  );
}
