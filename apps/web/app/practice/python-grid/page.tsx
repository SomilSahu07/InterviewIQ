"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import styles from "./practice.module.css";

type Exercise = {title: string; prompt: string; code: string; reference: string; criteria: string[]};
const endpoint = "/api/v1/practice/python-grid";

export default function PythonGrid() {
  const [exercise, setExercise] = useState<Exercise>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{provider:string; feedback:string}>();
  useEffect(() => {
    fetch(endpoint).then(r => {if (!r.ok) throw new Error(); return r.json();}).then(setExercise).catch(() => setError("The exercise could not load. Refresh to retry."));
  }, []);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true); setError(""); setResult(undefined);
    try {
      const res = await fetch(endpoint + "/feedback", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({answer:data.get("answer"), invitation:String(data.get("invitation")).trim(), adult_in_india:data.has("eligible"), consent:data.has("consent")})});
      if (res.status === 401) throw new Error("Sign in to your invited account first.");
      const body = await res.json();
      if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Check your submission and try again.");
      setResult(body);
    } catch (e) {setError(e instanceof Error ? e.message : "Unable to reach the server.");}
    finally {setBusy(false);}
  }
  return <main className={styles.page}>
    <nav><Link href="/">← InterviewIQ</Link><Link href="/access?mode=login">Sign in</Link></nav>
    <article><p className={styles.topic}>Python · Practice library</p>
    <h1>{exercise?.title || "Python practice"}</h1>
    {exercise && <><p>{exercise.prompt}</p><pre><code>{exercise.code}</code></pre>
    <details><summary>Check your answer</summary><p>{exercise.reference}</p><ul>{exercise.criteria.map(c => <li key={c}>{c}</li>)}</ul></details>
    <details><summary>Invited tester feedback</summary>
    <form onSubmit={submit}>
    <label>Your answer<textarea name="answer" required minLength={3} maxLength={1500} rows={5}/></label>
    <label>Invitation code<input name="invitation" type="password" required autoComplete="off" maxLength={128}/></label>
    <label><input type="checkbox" name="eligible" required/> I am 18 or older and currently in India.</label>
    <label><input type="checkbox" name="consent" required/> Send my practice answer to Google Gemini. It contains no personal or confidential information. Google may review it and use it to improve its products.</label>
    <button disabled={busy}>{busy ? "Getting feedback…" : "Get Gemini feedback"}</button>
    </form></details></>}
    {error && <p role="alert">{error}</p>}
    {result && <section aria-live="polite"><h2>{result.provider}</h2><p className={styles.feedback}>{result.feedback}</p></section>}
    </article></main>;
}
