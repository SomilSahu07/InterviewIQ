"use client";

import {
  useCallback,
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  BookOpen,
  Building2,
  CheckCircle2,
  ClipboardList,
  Download,
  Pencil,
  Plus,
  Users,
} from "lucide-react";

type Section = "admin" | "faculty";
type Person = { id: number; name: string; role: string };
type Cohort = {
  id: number;
  name: string;
  faculty_id: number;
  students: Pick<Person, "id" | "name">[];
};
type Question = {
  id: number;
  prompt: string;
  category: string;
  difficulty: string;
  concepts: string[];
  roles: string[];
  reference: string;
  rubric: string;
};
type Assessment = {
  id: number;
  title: string;
  cohort_id: number;
  category: string;
  difficulty: string;
  deadline: string;
  average: number | null;
  weak_topics: string[];
  question_ids: string[];
  results: {
    student: string;
    score: number | null;
    completed: boolean;
    interview_id: number | null;
  }[];
};
type Faculty = { cohorts: Cohort[]; assignments: Assessment[] };
type Admin = {
  users: Person[];
  providers: Record<string, string>;
  settings: { registration_open: boolean };
  usage: { requests_today: number; server_errors_today: number };
};
type Data = Faculty & { bank: Question[]; admin: Admin | null };
type Work = (
  path: string,
  method: string,
  body: unknown,
  notice: string,
) => Promise<boolean>;

const roles = ["STUDENT", "FACULTY", "PLACEMENT_OFFICER", "ADMIN"];
const jobs = [
  "Python Developer",
  "Java Developer",
  "Software Engineer",
  "Web Developer",
  "Data Analyst",
  "Data Scientist",
  "AI/ML Engineer",
];
const levels = ["Beginner", "Intermediate", "Advanced"];
const roleName = (r: string) =>
  ({
    STUDENT: "Student",
    FACULTY: "Faculty",
    PLACEMENT_OFFICER: "Placement officer",
    ADMIN: "Administrator",
  })[r] || r;
const api = async <T,>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch("/api/v1" + path, {
    ...init,
    cache: "no-store",
    credentials: "same-origin",
  });
  if (!response.ok) {
    const detail = await response.json().catch(() => null);
    const message = detail?.detail;
    throw new Error(
      typeof message === "string"
        ? message
        : Array.isArray(message)
          ? message.map((x) => x.msg).join(". ")
          : "Request failed (" + response.status + ").",
    );
  }
  return response.json() as Promise<T>;
};

function Panel({
  title,
  action,
  children,
}: {
  title: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="iq-inst-panel">
      <div className="iq-inst-top">
        <h3>{title}</h3>
        {action}
      </div>
      {children}
    </section>
  );
}
function TextField({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <label className="iq-inst-field">
      <span>{title}</span>
      {children}
    </label>
  );
}
function NewButton({
  open,
  click,
  label,
}: {
  open: boolean;
  click: () => void;
  label: string;
}) {
  return (
    <button className="iq-inst-button" type="button" onClick={click}>
      {open ? (
        "Cancel"
      ) : (
        <>
          <Plus size={15} />
          {label}
        </>
      )}
    </button>
  );
}
function findFields(e: FormEvent<HTMLFormElement>) {
  e.preventDefault();
  return new FormData(e.currentTarget);
}

function Assessments({
  data,
  work,
  busy,
}: {
  data: Data;
  work: Work;
  busy: boolean;
}) {
  const [adding, setAdding] = useState(false);
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("Beginner");
  const [selection, setSelection] = useState<string[]>([]);
  const [filter, setFilter] = useState("");
  const categories = [...new Set(data.bank.map((q) => q.category))].sort();
  const chosenCategory = category || categories[0] || "";
  const candidates = data.bank.filter(
    (q) => q.category === chosenCategory && q.difficulty === difficulty,
  );
  const shown = data.assignments.filter(
    (a) => !filter || String(a.cohort_id) === filter,
  );
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    const form = findFields(e);
    const ok = await work(
      "/faculty/assignments",
      "POST",
      {
        cohort_id: Number(form.get("cohort")),
        title: form.get("title"),
        category: chosenCategory,
        difficulty,
        deadline: new Date(String(form.get("deadline"))).toISOString(),
        question_ids: selection,
      },
      "Assessment assigned.",
    );
    if (ok) {
      setAdding(false);
      setSelection([]);
    }
  };
  return (
    <Panel
      title="Assessments"
      action={
        data.cohorts.length > 0 && (
          <NewButton
            open={adding}
            click={() => {
              setAdding(!adding);
              setSelection([]);
            }}
            label="Assign assessment"
          />
        )
      }
    >
      {adding && (
        <form className="iq-inst-form" onSubmit={submit}>
          <h4>Assign an assessment</h4>
          <div className="iq-inst-grid">
            <TextField title="Assessment title">
              <input
                name="title"
                required
                maxLength={140}
                placeholder="Database fundamentals"
              />
            </TextField>
            <TextField title="Cohort">
              <select name="cohort">
                {data.cohorts.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </TextField>
            <TextField title="Category">
              <select
                value={chosenCategory}
                onChange={(e) => {
                  setCategory(e.target.value);
                  setSelection([]);
                }}
              >
                {categories.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </TextField>
            <TextField title="Difficulty">
              <select
                value={difficulty}
                onChange={(e) => {
                  setDifficulty(e.target.value);
                  setSelection([]);
                }}
              >
                {levels.map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </TextField>
            <TextField title="Deadline (your local time)">
              <input type="datetime-local" name="deadline" required />
            </TextField>
          </div>
          <fieldset>
            <legend>Question set · {selection.length} selected</legend>
            {candidates.map((q) => (
              <label className="iq-inst-choice" key={q.id}>
                <input
                  type="checkbox"
                  checked={selection.includes(String(q.id))}
                  disabled={
                    !selection.includes(String(q.id)) && selection.length >= 12
                  }
                  onChange={(e) =>
                    setSelection(
                      e.target.checked
                        ? [...selection, String(q.id)]
                        : selection.filter((x) => x !== String(q.id)),
                    )
                  }
                />
                {q.prompt}
              </label>
            ))}
            {!candidates.length && (
              <p>
                Choose another category or difficulty to see available
                questions.
              </p>
            )}
          </fieldset>
          <button
            className="iq-inst-button primary"
            disabled={busy || !selection.length}
          >
            Assign to cohort
          </button>
        </form>
      )}
      {data.cohorts.length > 1 && (
        <TextField title="Filter by cohort">
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">All cohorts</option>
            {data.cohorts.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </TextField>
      )}
      {!shown.length && (
        <p className="iq-inst-empty">
          {data.cohorts.length
            ? "No assessments assigned to this cohort yet."
            : "Assessments will be available once an administrator creates a cohort."}
        </p>
      )}
      {shown.map((a) => (
        <details className="iq-inst-row" key={a.id}>
          <summary>
            <span>
              <strong>{a.title}</strong>
              <small>
                {data.cohorts.find((c) => c.id === a.cohort_id)?.name} ·{" "}
                {a.category} · {a.difficulty}
              </small>
            </span>
            <span className="iq-inst-count">
              {a.results.filter((r) => r.completed).length}/{a.results.length}{" "}
              complete
            </span>
          </summary>
          <div className="iq-inst-content">
            <div className="iq-inst-meta">
              <span>Due {new Date(a.deadline).toLocaleString()}</span>
              <span>
                {a.average === null
                  ? "Awaiting assessed work"
                  : "Average " + a.average + "/100"}
              </span>
            </div>
            {a.weak_topics.length > 0 && (
              <p>Topics averaging below 60/100: {a.weak_topics.join(", ")}</p>
            )}
            <details>
              <summary>Assigned questions ({a.question_ids.length})</summary>
              <ol>
                {a.question_ids.map((id) => (
                  <li key={id}>
                    {data.bank.find((q) => String(q.id) === id)?.prompt ||
                      "Archived question " + id}
                  </li>
                ))}
              </ol>
            </details>
            {a.results.length ? (
              <div className="iq-inst-table">
                <table>
                  <caption>Assessment results</caption>
                  <thead>
                    <tr>
                      <th>Student</th>
                      <th>Completion</th>
                      <th>Practice score · local DEMO</th>
                    </tr>
                  </thead>
                  <tbody>
                    {a.results.map((r, i) => (
                      <tr key={i}>
                        <td>{r.student}</td>
                        <td>
                          {r.completed
                            ? "Complete"
                            : r.interview_id
                              ? "Attempt recorded"
                              : "Pending"}
                        </td>
                        <td>{r.score === null ? "—" : r.score + "/100"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p>This cohort has no enrolled students.</p>
            )}
            <div className="iq-inst-actions">
              <a
                className="iq-inst-button"
                href={"/api/v1/faculty/export/" + a.id}
                download
              >
                <Download size={15} />
                Download CSV
              </a>
              <button
                type="button"
                disabled={busy}
                className="iq-inst-text danger"
                onClick={() => {
                  if (
                    window.confirm(
                      "Remove the assessment “" +
                        a.title +
                        "” and its cohort results?",
                    )
                  )
                    void work(
                      "/faculty/assignments/" + a.id,
                      "DELETE",
                      undefined,
                      "Assessment removed.",
                    );
                }}
              >
                Remove assessment
              </button>
            </div>
          </div>
        </details>
      ))}
    </Panel>
  );
}

function CohortEditor({
  cohort,
  people,
  work,
  busy,
  close,
}: {
  cohort: Cohort | null;
  people: Person[];
  work: Work;
  busy: boolean;
  close: () => void;
}) {
  const staff = people.filter((x) =>
    ["FACULTY", "PLACEMENT_OFFICER"].includes(x.role),
  );
  const students = people.filter((x) => x.role === "STUDENT");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(
    new Set(cohort?.students.map((s) => s.id) || []),
  );
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    const form = findFields(e);
    if (
      await work(
        "/admin/cohorts" + (cohort ? "/" + cohort.id : ""),
        cohort ? "PUT" : "POST",
        {
          name: form.get("name"),
          faculty_id: Number(form.get("faculty")),
          student_ids: [...selected],
        },
        "Cohort saved.",
      )
    )
      close();
  };
  return (
    <form onSubmit={submit} className="iq-inst-form">
      <h4>{cohort ? "Edit cohort" : "Create cohort"}</h4>
      <div className="iq-inst-grid">
        <TextField title="Cohort name">
          <input
            name="name"
            required
            defaultValue={cohort?.name}
            maxLength={100}
          />
        </TextField>
        <TextField title="Faculty or placement officer">
          <select
            name="faculty"
            required
            defaultValue={cohort?.faculty_id || ""}
          >
            <option value="" disabled>
              Select a staff member
            </option>
            {staff.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name} · #{u.id}
              </option>
            ))}
          </select>
        </TextField>
      </div>
      {!staff.length && (
        <p>
          Assign a faculty or placement officer role in People before creating a
          cohort.
        </p>
      )}
      <fieldset>
        <legend>Enrolled students · {selected.size}</legend>
        <input
          type="search"
          aria-label="Filter registered students"
          placeholder="Filter registered students"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="iq-inst-scroll">
          {students
            .filter((u) => u.name.toLowerCase().includes(search.toLowerCase()))
            .map((u) => (
              <label className="iq-inst-choice" key={u.id}>
                <input
                  type="checkbox"
                  checked={selected.has(u.id)}
                  onChange={() =>
                    setSelected((prev) => {
                      const next = new Set(prev);
                      if (next.has(u.id)) next.delete(u.id);
                      else next.add(u.id);
                      return next;
                    })
                  }
                />
                {u.name} · #{u.id}
              </label>
            ))}
        </div>
      </fieldset>
      <div className="iq-inst-actions">
        <button
          className="iq-inst-button primary"
          disabled={busy || !staff.length}
        >
          Save cohort
        </button>
        <button type="button" className="iq-inst-button" onClick={close}>
          Cancel
        </button>
      </div>
    </form>
  );
}

function Cohorts({
  data,
  work,
  busy,
}: {
  data: Data;
  work: Work;
  busy: boolean;
}) {
  const [editor, setEditor] = useState<Cohort | null | undefined>(undefined);
  return (
    <Panel
      title="Cohorts"
      action={
        data.admin &&
        editor === undefined && (
          <NewButton
            open={false}
            click={() => setEditor(null)}
            label="Create cohort"
          />
        )
      }
    >
      {editor !== undefined && data.admin && (
        <CohortEditor
          key={editor?.id || "new"}
          cohort={editor}
          people={data.admin.users}
          work={work}
          busy={busy}
          close={() => setEditor(undefined)}
        />
      )}
      {!data.cohorts.length && (
        <p className="iq-inst-empty">No cohorts assigned yet.</p>
      )}
      {data.cohorts.map((c) => (
        <details key={c.id} className="iq-inst-row">
          <summary>
            <span>
              <strong>{c.name}</strong>
              <small>
                {data.admin
                  ? data.admin.users.find((u) => u.id === c.faculty_id)?.name ||
                    "Faculty"
                  : "Assigned cohort"}
              </small>
            </span>
            <span className="iq-inst-count">{c.students.length} students</span>
          </summary>
          <div className="iq-inst-content">
            {c.students.length ? (
              <ul className="iq-inst-roster">
                {c.students.map((s) => (
                  <li key={s.id}>{s.name}</li>
                ))}
              </ul>
            ) : (
              <p>No students enrolled.</p>
            )}
            {data.admin && (
              <button
                type="button"
                className="iq-inst-button"
                onClick={() => setEditor(c)}
              >
                <Pencil size={14} />
                Edit cohort
              </button>
            )}
          </div>
        </details>
      ))}
    </Panel>
  );
}

function PersonRole({
  person,
  work,
  busy,
}: {
  person: Person;
  work: Work;
  busy: boolean;
}) {
  const [role, setRole] = useState(person.role);
  return (
    <tr>
      <td>
        {person.name}
        <small>Account #{person.id}</small>
      </td>
      <td>
        <select
          aria-label={"Role for " + person.name}
          value={role}
          onChange={(e) => setRole(e.target.value)}
        >
          {roles.map((r) => (
            <option key={r} value={r}>
              {roleName(r)}
            </option>
          ))}
        </select>
      </td>
      <td>
        <button
          type="button"
          className="iq-inst-button"
          disabled={busy || role === person.role}
          onClick={() => {
            if (
              window.confirm(
                "Change " +
                  person.name +
                  "’s role to " +
                  roleName(role) +
                  "? Their active sessions will end.",
              )
            )
              void work(
                "/admin/users/" + person.id,
                "PATCH",
                { role },
                "Role updated.",
              );
          }}
        >
          Save role
        </button>
      </td>
    </tr>
  );
}
function People({
  admin,
  work,
  busy,
}: {
  admin: Admin;
  work: Work;
  busy: boolean;
}) {
  const [search, setSearch] = useState("");
  const users = admin.users.filter((u) =>
    (u.name + " " + u.id + " " + roleName(u.role))
      .toLowerCase()
      .includes(search.toLowerCase()),
  );
  return (
    <Panel title="People and roles">
      <TextField title="Find an account">
        <input
          type="search"
          value={search}
          placeholder="Name, account number or role"
          onChange={(e) => setSearch(e.target.value)}
        />
      </TextField>
      <div className="iq-inst-table">
        <table>
          <thead>
            <tr>
              <th>Account</th>
              <th>Access role</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <PersonRole
                key={u.id + "-" + u.role}
                person={u}
                work={work}
                busy={busy}
              />
            ))}
          </tbody>
        </table>
        {!users.length && <p>No matching accounts.</p>}
      </div>
    </Panel>
  );
}

function BankEditor({
  q,
  work,
  busy,
  close,
}: {
  q: Question | null;
  work: Work;
  busy: boolean;
  close: () => void;
}) {
  const [selected, setSelected] = useState(q?.roles || ["Software Engineer"]);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    const form = findFields(e);
    const payload = {
      prompt: form.get("prompt"),
      category: form.get("category"),
      difficulty: form.get("difficulty"),
      rubric: form.get("rubric"),
      roles: selected,
      reference: form.get("reference"),
      concepts: String(form.get("concepts"))
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean),
    };
    if (
      await work(
        "/admin/questions" + (q ? "/" + q.id : ""),
        q ? "PUT" : "POST",
        payload,
        "Question saved.",
      )
    )
      close();
  };
  return (
    <form className="iq-inst-form" onSubmit={submit}>
      <h4>{q ? "Edit question" : "Add a question"}</h4>
      <TextField title="Question">
        <textarea
          name="prompt"
          defaultValue={q?.prompt}
          minLength={8}
          maxLength={1000}
          required
        />
      </TextField>
      <div className="iq-inst-grid">
        <TextField title="Category">
          <input
            name="category"
            required
            maxLength={64}
            defaultValue={q?.category}
          />
        </TextField>
        <TextField title="Difficulty">
          <select name="difficulty" defaultValue={q?.difficulty}>
            {levels.map((l) => (
              <option key={l}>{l}</option>
            ))}
          </select>
        </TextField>
        <TextField title="Evaluation rubric">
          <select name="rubric" defaultValue={q?.rubric}>
            {["Technical", "HR", "Behavioral"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </TextField>
      </div>
      <TextField title="Expected concepts (comma-separated)">
        <input name="concepts" required defaultValue={q?.concepts.join(", ")} />
      </TextField>
      <TextField title="Reference explanation">
        <textarea
          name="reference"
          minLength={8}
          maxLength={4000}
          required
          defaultValue={q?.reference}
        />
      </TextField>
      <fieldset>
        <legend>Applicable job roles</legend>
        <div className="iq-inst-grid">
          {jobs.map((j) => (
            <label className="iq-inst-choice" key={j}>
              <input
                type="checkbox"
                checked={selected.includes(j)}
                onChange={(e) =>
                  setSelected(
                    e.target.checked
                      ? [...selected, j]
                      : selected.filter((v) => v !== j),
                  )
                }
              />
              {j}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="iq-inst-actions">
        <button
          className="iq-inst-button primary"
          disabled={busy || !selected.length}
        >
          Save question
        </button>
        <button className="iq-inst-button" type="button" onClick={close}>
          Cancel
        </button>
      </div>
    </form>
  );
}
function Bank({
  bank,
  work,
  busy,
}: {
  bank: Question[];
  work: Work;
  busy: boolean;
}) {
  const [editor, setEditor] = useState<Question | null | undefined>(undefined);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const matches = bank.filter((q) =>
    (q.prompt + " " + q.category + " " + q.difficulty)
      .toLowerCase()
      .includes(search.toLowerCase()),
  );
  const index = Math.min(page, Math.max(0, Math.ceil(matches.length / 10) - 1));
  return (
    <Panel
      title="Question bank"
      action={
        editor === undefined && (
          <NewButton
            open={false}
            click={() => setEditor(null)}
            label="Add question"
          />
        )
      }
    >
      {editor !== undefined && (
        <BankEditor
          key={editor?.id || "new"}
          q={editor}
          work={work}
          busy={busy}
          close={() => setEditor(undefined)}
        />
      )}
      <TextField title="Search questions">
        <input
          type="search"
          placeholder="Question, topic or difficulty"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(0);
          }}
        />
      </TextField>
      {matches.slice(index * 10, index * 10 + 10).map((q) => (
        <details className="iq-inst-row" key={q.id}>
          <summary>
            <span>
              <strong>{q.prompt}</strong>
              <small>
                {q.category} · {q.difficulty} · {q.rubric}
              </small>
            </span>
          </summary>
          <div className="iq-inst-content">
            <h4>Reference explanation</h4>
            <p>{q.reference}</p>
            <p>
              <strong>Expected concepts</strong> · {q.concepts.join(", ")}
            </p>
            <p>
              <strong>Roles</strong> · {q.roles.join(", ")}
            </p>
            <div className="iq-inst-actions">
              <button
                type="button"
                className="iq-inst-button"
                onClick={() => setEditor(q)}
              >
                <Pencil size={14} />
                Edit
              </button>
              <button
                type="button"
                className="iq-inst-text danger"
                disabled={busy}
                onClick={() => {
                  if (
                    window.confirm(
                      "Delete this question from the question bank?",
                    )
                  )
                    void work(
                      "/admin/questions/" + q.id,
                      "DELETE",
                      undefined,
                      "Question deleted.",
                    );
                }}
              >
                Delete question
              </button>
            </div>
          </div>
        </details>
      ))}
      {matches.length ? (
        <div className="iq-inst-pager">
          <span>
            {index * 10 + 1}–{Math.min(index * 10 + 10, matches.length)} of{" "}
            {matches.length}
          </span>
          <button
            type="button"
            className="iq-inst-button"
            disabled={index === 0}
            onClick={() => setPage(index - 1)}
          >
            Previous
          </button>
          <button
            type="button"
            className="iq-inst-button"
            disabled={index * 10 + 10 >= matches.length}
            onClick={() => setPage(index + 1)}
          >
            Next
          </button>
        </div>
      ) : (
        <p>No matching questions.</p>
      )}
    </Panel>
  );
}

function Operations({
  admin,
  work,
  busy,
}: {
  admin: Admin;
  work: Work;
  busy: boolean;
}) {
  const names: Record<string, string> = {
    database: "Database",
    openai: "OpenAI",
    runner: "Code runner",
  };
  return (
    <>
      <Panel title="Service health">
        <dl>
          {Object.entries(admin.providers).map(([k, v]) => (
            <div key={k}>
              <dt>{names[k] || k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
          <div>
            <dt>API requests today (UTC)</dt>
            <dd>{admin.usage.requests_today}</dd>
          </div>
          <div>
            <dt>Server errors today (UTC)</dt>
            <dd>{admin.usage.server_errors_today}</dd>
          </div>
        </dl>
      </Panel>
      <Panel title="Application settings">
        <div className="iq-inst-top">
          <div>
            <strong>Student registration</strong>
            <p>
              {admin.settings.registration_open
                ? "Open to new student accounts."
                : "Closed to new student accounts."}
            </p>
          </div>
          <button
            type="button"
            className="iq-inst-button"
            disabled={busy}
            onClick={() =>
              void work(
                "/admin/settings",
                "PATCH",
                { registration_open: !admin.settings.registration_open },
                "Registration setting saved.",
              )
            }
          >
            {admin.settings.registration_open
              ? "Close registration"
              : "Open registration"}
          </button>
        </div>
      </Panel>
    </>
  );
}

export default function Institution({ section }: { section: Section }) {
  const [data, setData] = useState<Data | null>(null);
  const [view, setView] = useState("Assessments");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  const load = useCallback(async () => {
    const [faculty, bank, admin] = await Promise.all([
      api<Faculty>("/faculty"),
      api<Question[]>("/questions"),
      section === "admin" ? api<Admin>("/admin") : Promise.resolve(null),
    ]);
    return { ...faculty, bank, admin };
  }, [section]);
  useEffect(() => {
    let current = true;
    load()
      .then((value) => {
        if (current) {
          setData(value);
          setError("");
        }
      })
      .catch((e) => {
        if (current) setError(e.message);
      });
    return () => {
      current = false;
    };
  }, [load, retry]);
  const work: Work = async (path, method, body, msg) => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api(path, {
        method,
        headers:
          body === undefined ? {} : { "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      setNotice(msg);
      try {
        setData(await load());
      } catch {
        setError("Saved. Refresh to load the updated records.");
      }
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed.");
      return false;
    } finally {
      setBusy(false);
    }
  };
  const admin = section === "admin" ? data?.admin : null;
  const tabs = admin
    ? ["Assessments", "Cohorts", "People", "Question bank", "Operations"]
    : ["Assessments", "Cohorts"];
  const active = tabs.includes(view) ? view : "Assessments";
  const weak = [
    ...new Set(data?.assignments.flatMap((a) => a.weak_topics) || []),
  ];
  return (
    <div className="iq-inst" aria-busy={busy}>
      <style>{styles}</style>
      <header className="iq-inst-heading">
        <div>
          <p>
            {section === "admin"
              ? "Manage access, cohorts and placement assessments."
              : "Assign interview practice and review your cohorts’ results."}
          </p>
        </div>
        {data && (
          <button
            type="button"
            className="iq-inst-button"
            onClick={() => {
              setError("");
              setRetry((x) => x + 1);
            }}
          >
            Refresh
          </button>
        )}
      </header>
      {error && (
        <div role="alert" className="iq-inst-alert">
          {error}{" "}
          {!data && (
            <button type="button" onClick={() => setRetry((x) => x + 1)}>
              Retry
            </button>
          )}
        </div>
      )}
      {notice && (
        <p role="status" className="iq-inst-notice">
          {notice}
        </p>
      )}
      {!data && !error && <p role="status">Loading institution records…</p>}
      {data && (
        <>
          <div className="iq-inst-stats">
            {[
              { label: "Cohorts", value: data.cohorts.length, Icon: Building2 },
              {
                label: admin ? "Registered accounts" : "Enrolled students",
                value: admin
                  ? admin.users.length
                  : new Set(
                      data.cohorts.flatMap((c) => c.students.map((s) => s.id)),
                    ).size,
                Icon: Users,
              },
              {
                label: "Assessments",
                value: data.assignments.length,
                Icon: ClipboardList,
              },
              {
                label: "Completed attempts",
                value: data.assignments.reduce(
                  (n, a) => n + a.results.filter((r) => r.completed).length,
                  0,
                ),
                Icon: CheckCircle2,
              },
            ].map(({ label, value, Icon }) => (
              <div key={label}>
                <Icon size={18} aria-hidden="true" />
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>
          <nav aria-label="Institution sections" className="iq-inst-tabs">
            {tabs.map((t) => (
              <button
                type="button"
                key={t}
                aria-current={active === t ? "page" : undefined}
                onClick={() => {
                  setView(t);
                  setNotice("");
                  setError("");
                }}
              >
                {t}
              </button>
            ))}
          </nav>
          {active === "Assessments" && (
            <>
              {weak.length > 0 && (
                <div className="iq-inst-weak">
                  <BookOpen size={17} />
                  Topics averaging below 60/100 in an assessment:{" "}
                  {weak.join(", ")}
                </div>
              )}
              <Assessments data={data} work={work} busy={busy} />
            </>
          )}
          {active === "Cohorts" && (
            <Cohorts data={data} work={work} busy={busy} />
          )}
          {active === "People" && admin && (
            <People admin={admin} work={work} busy={busy} />
          )}
          {active === "Question bank" && admin && (
            <Bank bank={data.bank} work={work} busy={busy} />
          )}
          {active === "Operations" && admin && (
            <Operations admin={admin} work={work} busy={busy} />
          )}
        </>
      )}
    </div>
  );
}

const styles = `
.iq-inst{--ii-bg:var(--surface,Canvas);--ii-line:var(--border,#d9dfeb);--ii-accent:var(--accent,#4759ab);color:inherit;max-width:1200px;margin:auto;width:100%;font-size:14px}
.iq-inst *{box-sizing:border-box}.iq-inst-heading,.iq-inst-top,.iq-inst-actions,.iq-inst-pager{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.iq-inst h2,.iq-inst h3,.iq-inst h4,.iq-inst p{margin:0}.iq-inst h2{font-size:clamp(27px,4vw,40px);line-height:1.15;letter-spacing:-.045em}.iq-inst h3{font-size:21px;letter-spacing:-.025em}.iq-inst h4{font-size:16px}
.iq-inst p,.iq-inst small{line-height:1.55}.iq-inst-heading p{margin-top:8px}.iq-inst small{display:block;font-size:12px;opacity:.76}
.iq-inst-button,.iq-inst-text,.iq-inst-tabs button{font:inherit;font-weight:600;cursor:pointer}.iq-inst-button{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid var(--ii-line);padding:7px 12px;border-radius:8px;color:inherit;background:var(--ii-bg);text-decoration:none;font-size:13px}.iq-inst-button.primary{color:white;background:#354782;border-color:#354782}.iq-inst button:disabled{opacity:.5;cursor:default}.iq-inst .danger{color:#a43a39}
.iq-inst-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:24px 0}.iq-inst-stats>div,.iq-inst-panel{border:1px solid var(--ii-line);border-radius:14px;background:var(--ii-bg)}
.iq-inst-stats>div{padding:16px;display:grid;grid-template-columns:auto 1fr;align-items:center;gap:8px}.iq-inst-stats svg{color:var(--ii-accent)}.iq-inst-stats span{font-size:13px}.iq-inst-stats strong{font-variant-numeric:tabular-nums;font-size:30px;grid-column:1/-1;line-height:1.1;letter-spacing:-.05em}
.iq-inst-tabs{display:flex;overflow-x:auto;gap:4px;border-bottom:1px solid var(--ii-line);margin-bottom:18px}.iq-inst-tabs button{background:transparent;border:0;border-bottom:3px solid transparent;border-radius:0;padding:10px 12px;color:inherit;white-space:nowrap}.iq-inst-tabs button[aria-current]{border-color:var(--ii-accent);font-weight:750}
.iq-inst-panel{margin:14px 0;padding:20px}.iq-inst-panel>.iq-inst-top{margin-bottom:15px}.iq-inst-form{border:1px solid var(--ii-line);padding:16px;border-radius:10px;margin:16px 0;display:grid;gap:14px}.iq-inst-grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(210px,100%),1fr))}
.iq-inst-field{display:grid;gap:5px;font-size:13px;font-weight:650}.iq-inst-field input,.iq-inst-field textarea,.iq-inst-field select,.iq-inst-table select,.iq-inst fieldset input[type=search]{color:inherit;background:var(--ii-bg);font:inherit;font-weight:400;width:100%;min-height:39px;border:1px solid var(--ii-line);border-radius:7px;padding:8px 10px}.iq-inst textarea{resize:vertical}.iq-inst fieldset{border:1px solid var(--ii-line);border-radius:8px;padding:10px;min-width:0}.iq-inst legend{font-size:13px;font-weight:650;padding:0 6px}
.iq-inst-choice{display:flex;align-items:baseline;gap:8px;font-weight:400;padding:6px 0}.iq-inst input[type=checkbox]{accent-color:var(--ii-accent);width:15px;height:15px;flex:none}.iq-inst-scroll{max-height:220px;overflow:auto}.iq-inst-content{padding:12px 4px;display:grid;gap:12px}
.iq-inst-row{border-top:1px solid var(--ii-line);padding:12px 0}.iq-inst-row>summary{display:flex;align-items:center;gap:10px;cursor:pointer}.iq-inst-row>summary:before{content:"›";color:var(--ii-accent);font-size:22px;line-height:1}.iq-inst-row[open]>summary:before{transform:rotate(90deg)}.iq-inst-row strong{font-weight:650}
.iq-inst-count{margin-left:auto;font-size:12px;text-align:right;white-space:nowrap}.iq-inst-meta,.iq-inst-weak{display:flex;gap:16px;flex-wrap:wrap}.iq-inst-meta{font-size:13px}.iq-inst-weak,.iq-inst-alert,.iq-inst-notice{padding:10px 14px;border:1px solid var(--ii-line);border-radius:8px;margin:12px 0}.iq-inst-alert{color:#a93936}.iq-inst-notice{border-color:#78a48b}
.iq-inst-actions{justify-content:flex-start}.iq-inst-text{padding:7px 0;border:0;background:transparent;font-size:13px}.iq-inst-table{overflow:auto}.iq-inst table{width:100%;border-collapse:collapse;font-size:14px}.iq-inst table :is(th,td){padding:10px 6px;border-bottom:1px solid var(--ii-line);text-align:left}.iq-inst caption{text-align:left;font-weight:650}.iq-inst-pager{justify-content:flex-end;margin-top:14px}.iq-inst-roster{display:flex;gap:7px;flex-wrap:wrap;list-style:none;padding:0;margin:0}.iq-inst-roster li{border:1px solid var(--ii-line);border-radius:6px;padding:4px 8px}.iq-inst-empty{padding:12px 0}.iq-inst dl{margin:0}.iq-inst dl div{display:flex;justify-content:space-between;gap:8px;padding:10px 0;border-top:1px solid var(--ii-line)}.iq-inst dd{margin:0;font-weight:650}.iq-inst :focus-visible{outline:2px solid var(--ii-accent);outline-offset:2px}
@media(max-width:700px){.iq-inst-stats{grid-template-columns:1fr 1fr}.iq-inst-panel{padding:13px}.iq-inst-row>summary{align-items:flex-start}.iq-inst-count{white-space:normal}.iq-inst-grid{grid-template-columns:1fr}.iq-inst-stats>div{padding:12px}}
`;
