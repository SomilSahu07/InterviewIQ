"use client";
import Link from "next/link";
import {useEffect, useState} from "react";
import styles from "../practice/python-grid/practice.module.css";

const endpoint = "/api/v1/practice/python-grid";
const tools = {hint:"Get a hint",feedback:"Review my answer",followup:"Ask a follow-up"};
type Tool = keyof typeof tools;
type Exercise = {title:string; prompt:string; code:string; reference:string};
export default function Coach() {
  const [topic,setTopic]=useState("python");
  const [tool,setTool]=useState<Tool>("feedback");
  const [exercise,setExercise]=useState<Exercise>();
  const [answer,setAnswer]=useState("");
  const [consent,setConsent]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [result,setResult]=useState<{provider:string;feedback:string}>();
  useEffect(()=>{if(new URLSearchParams(window.location.search).get("tool")==="hint")setTool("hint");},[]);
  useEffect(()=>{
    const ctrl=new AbortController();
    fetch(endpoint+"?topic="+topic,{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(setExercise).catch(()=>{if(!ctrl.signal.aborted)setError("Refresh to load the exercise.");});
    return ()=>ctrl.abort();
  },[topic]);
  async function run(){
    setBusy(true);setError("");setResult(undefined);
    try{
      const r=await fetch(endpoint+"/feedback",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({topic,action:tool,answer:tool==="feedback"?answer:"",consent,adult_in_india:consent})});
      const data=await r.json();
      if(!r.ok)throw Error(typeof data.detail==="string"?data.detail:"Unable to complete the request.");
      setResult(data);
    }catch(e){setError(e instanceof Error?e.message:"Please try again.");}finally{setBusy(false);}
  }
  return <main className={styles.page}><nav><Link href="/">← InterviewIQ</Link></nav>
  <h1>AI interview coach</h1><label>Practice topic<select disabled={busy} value={topic} onChange={e=>{setTopic(e.target.value);setAnswer("");setResult(undefined);setExercise(undefined);setError("");}}><option value="python">Python</option><option value="sql">SQL</option><option value="systems">Operating systems</option></select></label>
  {exercise && <article><h2>{exercise.title}</h2><p>{exercise.prompt}</p>{exercise.code && <pre>{exercise.code}</pre>}
  <details><summary>See the reference answer</summary><p>{exercise.reference}</p></details>
  <fieldset disabled={busy}><legend>How can Gemini help?</legend>{(Object.keys(tools) as Tool[]).map(k=><label key={k}><span><input type="radio" checked={tool===k} onChange={()=>{setTool(k);setResult(undefined);setError("");}}/> {tools[k]}</span></label>)}</fieldset>
  <form onSubmit={e=>{e.preventDefault();void run();}}>
  {tool==="feedback" && <label>Your practice answer<textarea required minLength={3} maxLength={1500} rows={4} value={answer} disabled={busy} onChange={e=>setAnswer(e.target.value)}/></label>}
  <label><input type="checkbox" required checked={consent} onChange={e=>setConsent(e.target.checked)}/> I am 18 or older, currently in India, and agree to send this exercise and any submitted answer to Google Gemini. I will use fictional examples. Google may review submissions.</label>
  <button disabled={busy}>{busy?"Asking Gemini…":tools[tool]}</button></form></article>}
  {error && <p role="alert">{error}</p>}{result && <section aria-live="polite"><h2>{result.provider}</h2><p className={styles.feedback}>{result.feedback}</p></section>}</main>;
}
