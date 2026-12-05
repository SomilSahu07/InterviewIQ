"use client";
import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
const titles: Record<string, string> = {
  login: "Welcome back",
  register: "Create your workspace",
  forgot: "Request a reset code",
  reset: "Reset your password",
};
export default function AccessForm({
  mode,
  section,
}: {
  mode: string;
  section?: string;
}) {
  const destination =
    section &&
    [
      "interviews",
      "resumes",
      "jobs",
      "coding",
      "questions",
      "roadmap",
      "profile",
      "admin",
      "faculty",
    ].includes(section)
      ? section
      : "";
  const suffix = destination ? "&section=" + destination : "";
  const kind = Object.hasOwn(titles, mode) ? mode : "login",
    router = useRouter();
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = Object.fromEntries(new FormData(e.currentTarget));
      const res = await fetch("/api/v1/auth/" + kind, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      const body = await res.json();
      if (!res.ok)
        throw Error(
          typeof body.detail === "string"
            ? body.detail
            : "Please check the fields and try again.",
        );
      router.push(
        kind === "forgot"
          ? "/access?mode=reset"
          : kind === "reset"
            ? "/access?mode=login"
            : "/workspace" + (destination ? "?section=" + destination : ""),
      );
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to connect.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <h1>{titles[kind]}</h1>
      <form onSubmit={submit}>
        {kind === "register" && (
          <label>
            Name
            <input name="name" autoComplete="name" required maxLength={100} />
          </label>
        )}
        {kind !== "reset" ? (
          <label>
            Email address
            <input name="email" type="email" required autoComplete="email" />
          </label>
        ) : (
          <label>
            Code from your reset email
            <input name="token" autoComplete="one-time-code" required />
          </label>
        )}
        {kind !== "forgot" && (
          <label>
            {kind === "reset" ? "New password" : "Password"}
            <input
              name="password"
              type="password"
              autoComplete={
                kind === "login" ? "current-password" : "new-password"
              }
              minLength={kind === "login" ? 1 : 10}
              maxLength={256}
              required
            />
          </label>
        )}
        {error && <p role="alert">{error}</p>}
        <button className="indigobtn" disabled={busy}>
          {busy
            ? "Working…"
            : {
                login: "Sign in",
                register: "Create account",
                forgot: "Send reset code",
                reset: "Reset password",
              }[kind]}
        </button>
      </form>
      <nav>
        {kind !== "login" && (
          <Link href={"/access?mode=login" + suffix}>Sign in</Link>
        )}
        {kind === "login" && (
          <>
            <Link href={"/access?mode=register" + suffix}>Create account</Link>
            <Link href="/access?mode=forgot">Forgot password?</Link>
          </>
        )}
        {kind === "forgot" && (
          <Link href="/access?mode=reset">Enter a reset code</Link>
        )}
      </nav>
    </>
  );
}
