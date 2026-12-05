import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  AudioLines,
  BookOpen,
  Braces,
  Check,
  FileSearch,
  GitBranch,
  GraduationCap,
  Mic,
  ScanText,
  Sparkles,
} from "lucide-react";
import Brand from "../components/Brand";
const features = [
  {
    icon: FileSearch,
    title: "Know your resume",
    text: "Trace each skill to a line in your resume. Turn your projects into questions worth rehearsing.",
    link: "resumes",
    cta: "Explore resume analysis",
  },
  {
    icon: GitBranch,
    title: "Practice the follow-up",
    text: "Work through one question at a time. Your answer shapes the difficulty and what comes next.",
    link: "interviews",
    cta: "Explore mock interviews",
  },
  {
    icon: Braces,
    title: "Build coding fluency",
    text: "Solve focused problems, inspect test cases and explain the cost of your approach.",
    link: "coding",
    cta: "Explore coding practice",
  },
];
export default function Landing() {
  return (
    <main className="landing">
      <header className="publicnav">
        <Brand />
        <nav aria-label="Main navigation">
          <a href="#features">Features</a>
          <a href="#workflow">How it works</a>
          <Link href="/ai-practice">AI practice</Link>
        </nav>
        <div>
          <Link href="/access?mode=login" className="signin">
            Sign in
          </Link>
          <Link href="/access?mode=register" className="inkbtn">
            Get started <ArrowUpRight size={15} />
          </Link>
        </div>
      </header>
      <section className="hero">
        <div className="herocopy">
          <p className="eyebrow">
            <span /> Engineering interview preparation
          </p>
          <h1>
            Walk into your
            <br /> next interview
            <br />
            <em>prepared.</em>
          </h1>
          <p className="lead">
            Quiz yourself on Python, SQL, and 13 more topics. Pick an option, check your score, or ask Gemini to explain the answer.
          </p>
          <div className="herobuttons">
            <Link href="/ai-practice" className="indigobtn">
              Try the AI interview coach <ArrowRight size={18} />
            </Link>
            <Link href="/ai-practice?tool=hint">Get an AI hint <ArrowRight size={15} /></Link>
          </div>
        </div>
        <div className="studio">
          <div className="studiotop">
            <span>
              <AudioLines size={18} /> Interview studio
            </span>
            <small>Sample question</small>
          </div>
          <div className="signal" aria-hidden="true">
            {Array.from({ length: 51 }, (_, i) => (
              <i
                key={i}
                style={{
                  height:
                    6 +
                    Math.round(
                      44 *
                        Math.abs(Math.sin(i * 1.9)) *
                        Math.exp(-(((i - 25) / 18) ** 2)),
                    ),
                }}
              />
            ))}
          </div>
          <div className="qcard">
            <div className="qmeta">
              <span className="lighticon">
                <Mic size={16} />
              </span>{" "}
              TECHNICAL INTERVIEW
            </div>
            <h2>
              After grid = [[0] * 3] * 3, how many distinct inner lists exist?
            </h2>
            <Link href="/ai-practice" className="signin">Practice the grid MCQ <ArrowRight size={15} /></Link>
            <div className="qfoot">
              <span>System design</span>
              <span>Intermediate</span>
            </div>
          </div>
          <div className="studiofoot">
            <span>
              <i /> Adaptive follow-up
            </span>
            <GitBranch size={19} />
          </div>
        </div>
      </section>
      <section className="featuresection" id="features">
        <p className="eyebrow">
          <span /> Practice workspace
        </p>
        <h2>Prepare for every part of the interview.</h2>
        <div className="featuregrid">
          {features.map((f) => (
            <article key={f.title}>
              <div className="featureicon">
                <f.icon size={23} />
              </div>
              <h3>{f.title}</h3>
              <p>{f.text}</p>
              <Link href={"/workspace?section=" + f.link}>
                {f.cta} <ArrowUpRight size={15} />
              </Link>
            </article>
          ))}
        </div>
      </section>
      <section className="how" id="workflow">
        <div>
          <p className="eyebrow">
            <span /> How it works
          </p>
          <h2>
            From resume to
            <br />
            practice plan.
          </h2>
        </div>
        <ol>
          {[
            [
              ScanText,
              "Start with evidence",
              "Upload your resume and compare it with a target job.",
            ],
            [
              Sparkles,
              "Rehearse your answer",
              "Choose a role, question source and difficulty. Answer by text or voice.",
            ],
            [
              BookOpen,
              "Review and repeat",
              "Read the rubric, inspect your evidence and follow a targeted study plan.",
            ],
          ].map(([Icon, title, copy], i) => {
            const Sym = Icon as typeof Check;
            return (
              <li key={i}>
                <Sym size={22} />
                <div>
                  <h3>{String(title)}</h3>
                  <p>{String(copy)}</p>
                </div>
              </li>
            );
          })}
        </ol>
      </section>
      <section id="faq" className="faq">
        <GraduationCap size={27} />
        <h2>Frequently asked questions</h2>
        {[
          [
            "What does my readiness score mean?",
            "It summarizes available practice interview scores, judged coding outcomes and resume completeness. It tracks practice progress and does not predict hiring.",
          ],
          [
            "Can I use InterviewIQ without an AI account?",
            "Yes. The local practice mode uses a curated question bank, adaptive selection and explicitly labelled evidence checks. Live AI feedback and transcription require a configured provider.",
          ],
          [
            "What can my faculty see?",
            "Faculty can see assigned cohort rosters and results for their assessments. Your private resume, personal interviews and recordings are outside those views.",
          ],
        ].map(([q, a]) => (
          <details key={q}>
            <summary>{q}</summary>
            <p>{a}</p>
          </details>
        ))}
      </section>
      <footer>
        <Brand />
        <span>Interview preparation for engineering students</span>
        <a href="#features">Back to features ↑</a>
      </footer>
    </main>
  );
}
