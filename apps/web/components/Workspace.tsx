"use client";
import PasswordField from "./PasswordField";
import ChoiceQuestion from "./ChoiceQuestion";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BookOpen,
  BriefcaseBusiness,
  CalendarDays,
  ChartNoAxesCombined,
  ChevronRight,
  ClipboardList,
  Code2,
  FileText,
  GraduationCap,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  Mic,
  Settings2,
  ShieldCheck,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";
import { api } from "./api";
import Brand from "./Brand";
import { Indicator, ScoreChart } from "./Indicators";
import Practice from "./Practice";
import Institution from "./Institution";
import InterviewStudio from "./InterviewStudio";
import "./workspace.css";
type User = {
  id: number;
  name: string;
  email: string;
  role: string;
  target_role: string;
};
type Assignment = {
  id: number;
  title: string;
  deadline: string;
  completed: boolean;
  interview_id: number | null;
};
type Dashboard = {
  assessment_sources: string[];
  readiness: number | null;
  completed_interviews: number;
  technical: number | null;
  communication: number | null;
  job_match: number | null;
  resume_completeness: number | null;
  hr: number | null;
  coding_accuracy: number | null;
  weaknesses: { topic: string; score: number; change: number | null }[];
  trend: { date: string; score: number }[];
  activities: { date: string; label: string }[];
  assignments: Assignment[];
};
type Task = {
  id: string;
  topic: string;
  day: number;
  week: number;
  activity: string;
  priority: string;
  minutes: number;
  reason: string;
  completed: boolean;
};
const sections = [
  ["overview", "Overview", LayoutDashboard],
  ["interviews", "Mock interviews", Mic],
  ["resumes", "Resume analysis", FileText],
  ["jobs", "Job matching", BriefcaseBusiness],
  ["coding", "Coding practice", Code2],
  ["questions", "Question bank", BookOpen],
  ["roadmap", "Learning roadmap", ListChecks],
  ["faculty", "Faculty dashboard", GraduationCap],
  ["admin", "Administration", ShieldCheck],
  ["profile", "Profile settings", Settings2],
] as const;
const href = (section: string) => "/workspace?section=" + section;
function clearDrafts() {
  try {
    for (const key of Object.keys(sessionStorage))
      if (key.startsWith("iq-draft:")) sessionStorage.removeItem(key);
  } catch {
    /* Storage may be disabled. */
  }
}
function Info({ children }: { children: ReactNode }) {
  return (
    <p className="wsinfo" role="status">
      {children}
    </p>
  );
}
function Box({
  title,
  icon,
  children,
}: {
  title: string;
  icon: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="wsbox">
      <h2>
        {icon}
        {title}
      </h2>
      {children}
    </section>
  );
}
function PracticeTools() {
  return (
    <section className="wstools" aria-label="Practice tools">
      <div className="wstage">
        <div>
          <div className="wstageheading">
            <Sparkles size={18} /> GEMINI PRACTICE
          </div>
          <h2>AI interview coach</h2>
          <p>
            Practice 77 multiple-choice questions across 15 topics. Get a hint,
            an explanation, or a follow-up quiz.
          </p>
          <Link className="wsprimary" href="/ai-practice">
            Start a quiz <ArrowRight size={16} />
          </Link>
        </div>
      </div>
      <div className="wsshortcuts">
        {(
          [
            [
              "interviews",
              "Mock interviews",
              "Take a timed round and review your answers with Gemini.",
              Mic,
            ],
            [
              "resumes",
              "Resume analysis",
              "Check your evidence and get a suggested edit.",
              FileText,
            ],
            [
              "jobs",
              "Job matching",
              "Compare requirements and turn skill gaps into practice tasks.",
              BriefcaseBusiness,
            ],
            [
              "coding",
              "Coding practice",
              "Choose an approach, then try it in the editor.",
              Code2,
            ],
          ] as const
        ).map(([key, title, description, Icon]) => (
          <Link className="wsbox" href={href(key)} key={key}>
            <Icon size={21} />
            <h2>{title}</h2>
            <p>{description}</p>
            <ArrowRight size={16} />
          </Link>
        ))}
      </div>
    </section>
  );
}
function Overview({ data }: { data: Dashboard }) {
  const router = useRouter(),
    [error, setError] = useState("");
  async function start(a: Assignment) {
    try {
      const i = await api<{ id: number }>(`/assignments/${a.id}/start`, "POST");
      router.push(href("interviews") + "&id=" + i.id);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <>
      {Boolean(data.assessment_sources?.length) && (
        <p className="method">
          Interview feedback sources · {data.assessment_sources.join(" / ")}
        </p>
      )}
      <div className="indicators">
        <Indicator
          label="Practice readiness"
          value={data.readiness}
          suffix="%"
        />
        <Indicator
          label="Completed interviews"
          value={data.completed_interviews}
        />
        <Indicator
          label="Resume completeness"
          value={data.resume_completeness}
          suffix="%"
        />
        <Indicator label="Job coverage" value={data.job_match} suffix="%" />
      </div>
      <div className="wscolumns">
        <Box title="Interview progress" icon={<ChartNoAxesCombined />}>
          <ScoreChart trend={data.trend} />
        </Box>
        <Box title="Performance by area" icon={<ClipboardList />}>
          {[
            ["Technical", data.technical],
            ["Communication", data.communication],
            ["Coding accuracy", data.coding_accuracy],
            ["HR preparation", data.hr],
          ].map(([label, value]) => (
            <div className="scorerow" key={String(label)}>
              <span>{label}</span>
              <progress max={100} value={value === null ? 0 : Number(value)} />
              <b>{value === null ? "—" : value + "%"}</b>
            </div>
          ))}
        </Box>
        <Box title="Skills to revisit" icon={<BookOpen />}>
          {data.weaknesses.length ? (
            data.weaknesses.map((w) => (
              <div key={w.topic} className="listrow">
                <span>{w.topic}</span>
                <b>
                  {w.score}/100 {w.change !== null && `(Δ ${w.change})`}
                </b>
              </div>
            ))
          ) : (
            <p className="emptyhint">
              Your next completed interview will provide the first skill scores.
            </p>
          )}
          <Link className="wslink" href={href("roadmap")}>
            View learning roadmap <ChevronRight size={15} />
          </Link>
        </Box>
        <Box title="Assigned assessments" icon={<CalendarDays />}>
          {data.assignments.length ? (
            data.assignments.map((a) => (
              <div key={a.id} className="listrow">
                <span>
                  {a.title}
                  <small>Due {new Date(a.deadline).toLocaleString()}</small>
                </span>
                <button
                  onClick={() => start(a)}
                  disabled={
                    !a.interview_id && new Date(a.deadline) < new Date()
                  }
                >
                  {a.completed ? "Review" : a.interview_id ? "Resume" : "Start"}
                </button>
              </div>
            ))
          ) : (
            <p className="emptyhint">
              Assessments from your faculty will appear here.
            </p>
          )}
          {error && <Info>{error}</Info>}
        </Box>
      </div>
      <Box title="Recent activity" icon={<ListChecks />}>
        {data.activities.length ? (
          data.activities.map((a, i) => (
            <div className="listrow" key={i}>
              <span>{a.label}</span>
              <small>{new Date(a.date).toLocaleDateString()}</small>
            </div>
          ))
        ) : (
          <p className="emptyhint">
            Upload a resume or begin an interview to start your activity
            history.
          </p>
        )}
      </Box>
      <p className="method">
        Readiness averages the available interview score, coding accuracy and
        resume completeness. Each available component has equal weight.
      </p>
    </>
  );
}
function Roadmap() {
  const [days, setDays] = useState(7),
    [items, setItems] = useState<Task[] | null>(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<{ items: Task[] }>("/roadmap?days=" + days)
      .then((d) => {
        if (live) setItems(d.items);
      })
      .catch((e) => {
        if (live) setError(e.message);
      });
    return () => {
      live = false;
    };
  }, [days]);
  const [saving, setSaving] = useState(false);
  async function toggle(t: Task) {
    const mark = (completed: boolean) =>
      setItems(
        (prev) =>
          prev?.map((i) => (i.id === t.id ? { ...i, completed } : i)) ?? null,
      );
    setSaving(true);
    mark(!t.completed);
    try {
      await api("/roadmap/" + t.id, "PATCH", { completed: !t.completed });
    } catch (e) {
      mark(t.completed);
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }
  return (
    <Box title="Personalized study plan" icon={<CalendarDays />}>
      <div className="wsactions">
        {[7, 30].map((n) => (
          <button
            disabled={saving || busy}
            aria-pressed={days === n}
            key={n}
            onClick={() => setDays(n)}
          >
            {n} days
          </button>
        ))}
        {Boolean(items?.length) && (
          <button
            disabled={busy || saving}
            onClick={async () => {
              setBusy(true);
              try {
                const d = await api<{ items: Task[]; provider?: string }>(
                  "/roadmap/wording?days=" + days,
                  "POST",
                );
                if (d.items) setItems(d.items);
                setError(d.provider || "Wording updated.");
              } catch (e) {
                setError((e as Error).message);
              } finally {
                setBusy(false);
              }
            }}
          >
            {busy ? "Refining…" : "Refine wording with AI"}
          </button>
        )}
      </div>
      {error && <Info>{error}</Info>}
      {items === null ? (
        <Info>Loading your plan…</Info>
      ) : !items.length ? (
        <Info>
          Upload a resume or finish a practice interview to generate your first
          plan.
        </Info>
      ) : (
        items.map((t) => (
          <label className="taskrow" key={t.id}>
            <input
              type="checkbox"
              checked={t.completed}
              disabled={saving || busy}
              onChange={() => toggle(t)}
            />
            <div>
              <small>
                WEEK {t.week} · DAY {t.day} · {t.priority.toUpperCase()}{" "}
                PRIORITY · {t.minutes} MIN
              </small>
              <h3>{t.topic}</h3>
              <p>{t.activity}</p>
              <small>{t.reason}</small>
            </div>
          </label>
        ))
      )}
    </Box>
  );
}
function Questions() {
  const [q, setQ] = useState(""),
    [rows, setRows] = useState<
      {
        id: number;
        prompt: string;
        category: string;
        difficulty: string;
        reference: string;
        concepts: string[];
        choices: string[];
      }[]
    >([]),
    [error, setError] = useState("");
  useEffect(() => {
    api<typeof rows>("/questions")
      .then(setRows)
      .catch((e) => setError(e.message));
  }, []);
  const filtered = rows.filter((r) =>
    (r.prompt + " " + r.category + " " + r.difficulty)
      .toLowerCase()
      .includes(q.toLowerCase()),
  );
  return (
    <Box title="Explore the question bank" icon={<BookOpen />}>
      <label className="wsfield">
        Search by topic, difficulty or question
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search the question bank"
        />
      </label>
      <p>{filtered.length} questions</p>
      {error && <Info>{error}</Info>}
      {filtered.map((r) => (
        <details className="qrow" key={r.id}>
          <summary>
            <small>
              {r.category} · {r.difficulty}
            </small>
            {r.prompt}
          </summary>
          <ChoiceQuestion
            options={r.choices}
            correct={r.choices.indexOf(r.reference)}
            explanation={r.reference}
          />
          <small>{r.concepts.join(" · ")}</small>
        </details>
      ))}
    </Box>
  );
}
function Profile({ user, update }: { user: User; update: (u: User) => void }) {
  const [message, setMessage] = useState(""),
    [confirm, setConfirm] = useState(false);
  const router = useRouter();
  async function handle(e: FormEvent<HTMLFormElement>, action: string) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    try {
      if (action === "profile") update(await api<User>("/profile", "PATCH", f));
      if (action === "password") await api("/auth/password", "POST", f);
      if (action === "delete") {
        await api("/profile", "DELETE", f);
        clearDrafts();
        router.replace("/");
        return;
      }
      setMessage("Changes saved.");
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  return (
    <>
      <Box title="Student profile" icon={<UserRound />}>
        <form className="wsform" onSubmit={(e) => handle(e, "profile")}>
          <label>
            Name
            <input required name="name" defaultValue={user.name} />
          </label>
          <label>
            Target role
            <input name="target_role" defaultValue={user.target_role} />
          </label>
          <span>
            {user.email} · {user.role}
          </span>
          <button>Save profile</button>
        </form>
      </Box>
      <Box title="Account security" icon={<ShieldCheck />}>
        <form className="wsform" onSubmit={(e) => handle(e, "password")}>
          <PasswordField
            label="Current password"
            autoComplete="current-password"
            name="current_password"
            required
          />
          <PasswordField
            label="New password"
            minLength={10}
            autoComplete="new-password"
            name="password"
            required
          />
          <button>Change password</button>
        </form>
        <button className="dangerlink" onClick={() => setConfirm(!confirm)}>
          Delete account
        </button>
        {confirm && (
          <form className="wsform" onSubmit={(e) => handle(e, "delete")}>
            <p>
              This permanently deletes your private practice records and
              uploaded files.
            </p>
            <PasswordField label="Confirm password" name="password" required />
            <button>Permanently delete account</button>
          </form>
        )}
      </Box>
      {message && <Info>{message}</Info>}
    </>
  );
}
export default function Workspace({
  section,
  initialId,
}: {
  section: string;
  initialId?: number;
}) {
  const [user, setUser] = useState<User | null>(null),
    [data, setData] = useState<Dashboard | null>(null),
    [error, setError] = useState(""),
    [menu, setMenu] = useState(false),
    [guest, setGuest] = useState(false);
  const router = useRouter();
  useEffect(() => {
    let active = true;
    api<User>("/profile")
      .then(async (u) => {
        if (!active) return;
        setUser(u);
        if (section === "overview") {
          const next = await api<Dashboard>("/dashboard");
          if (active) setData(next);
        }
      })
      .catch((e) => {
        if (!active) return;
        if (e.message === "Please sign in.") {
          setGuest(true);
          if (section !== "overview")
            router.replace(
              "/access?mode=login&section=" + encodeURIComponent(section),
            );
        } else setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [router, section]);
  const available = sections.filter(
    ([key]) =>
      (key !== "admin" || user?.role === "ADMIN") &&
      (key !== "faculty" ||
        ["FACULTY", "PLACEMENT_OFFICER", "ADMIN"].includes(user?.role || "")),
  );
  const active = available.find(([key]) => key === section);
  return (
    <div className="worklayout">
      <aside className={menu ? "open" : ""}>
        <Brand />
        <button
          className="mobileclose"
          aria-label="Close navigation"
          onClick={() => setMenu(false)}
        >
          <X />
        </button>
        <small>WORKSPACE</small>
        <nav>
          <Link href="/ai-practice">
            <Sparkles size={18} /> AI interview coach
          </Link>
          {available.map(([key, label, Icon]) => (
            <Link
              key={key}
              aria-current={section === key ? "page" : undefined}
              href={href(key)}
              onClick={() => setMenu(false)}
            >
              <Icon size={18} />
              {label}
            </Link>
          ))}
        </nav>
        <div className="wsuser">
          <div>{user?.name.slice(0, 1) || "·"}</div>
          <span>
            {user?.name || "Workspace"}
            <small>{user?.role.replaceAll("_", " ").toLowerCase()}</small>
          </span>
          {user && (
            <button
              title="Sign out"
              aria-label="Sign out"
              onClick={async () => {
                await api("/auth/logout", "POST");
                clearDrafts();
                setUser(null);
                setData(null);
                setGuest(true);
                router.replace("/");
              }}
            >
              <LogOut size={17} />
            </button>
          )}
        </div>
      </aside>
      <main>
        <header>
          <button aria-label="Open navigation" onClick={() => setMenu(true)}>
            <Menu />
          </button>
          <span>
            Workspace <ChevronRight size={13} /> {active?.[1] || "Overview"}
          </span>
          {user ? (
            <UserRound size={17} />
          ) : (
            <div className="wsaccess">
              <Link href="/access?mode=login">Sign in</Link>
              <Link href="/access?mode=register">Create account</Link>
            </div>
          )}
        </header>
        <div className="wsbody">
          <h1>
            {section === "overview" && user
              ? "Welcome back, " + user.name.split(" ")[0]
              : section === "overview"
                ? "Practice workspace"
                : active?.[1] || "Workspace"}
          </h1>
          {section === "overview" && <PracticeTools />}
          {error && (
            <div role="alert">
              <Info>{error}</Info>
              {!user && (
                <button type="button" onClick={() => window.location.reload()}>
                  Retry connection
                </button>
              )}
            </div>
          )}
          {!user && error ? null : !user ? (
            guest ? (
              <Info>
                Sign in to save interviews, compare documents, and track your
                progress.
              </Info>
            ) : (
              <Info>Loading your workspace…</Info>
            )
          ) : section === "overview" ? (
            data ? (
              <Overview data={data} />
            ) : null
          ) : section === "interviews" ? (
            <InterviewStudio initialId={initialId} />
          ) : section === "questions" ? (
            <Questions />
          ) : section === "roadmap" ? (
            <Roadmap />
          ) : section === "profile" ? (
            <Profile user={user} update={setUser} />
          ) : section === "resumes" ||
            section === "jobs" ||
            section === "coding" ? (
            <Practice section={section} />
          ) : active && (section === "admin" || section === "faculty") ? (
            <Institution section={section} />
          ) : (
            <Info>This section is unavailable.</Info>
          )}
        </div>
      </main>
    </div>
  );
}
