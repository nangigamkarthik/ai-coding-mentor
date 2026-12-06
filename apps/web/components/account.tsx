"use client";
import { useState, type FormEvent } from "react";
import { api } from "../lib/api";

export default function Account({ login }: { login: (token: string) => void }) {
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true); setError("");
    try {
      if (register) await api("/auth/register", undefined, { method: "POST", body: JSON.stringify(data) });
      const result = await api<{access_token: string}>("/auth/login", undefined, {
        method: "POST", body: JSON.stringify({email: data.email, password: data.password})
      });
      login(result.access_token);
    } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  return <main className="access"><section><p className="label">Python review workspace</p>
    <h1>{register ? "Create an account" : "Welcome back"}</h1>
    <form onSubmit={submit}>
      {register && <><label>Display name<input name="display_name" required maxLength={100}/></label>
        <label>Experience<select name="skill_level" defaultValue="BEGINNER">
          <option>BEGINNER</option><option>INTERMEDIATE</option><option>EXPERT</option></select></label></>}
      <label>Email<input name="email" type="email" autoComplete="email" required/></label>
      <label>Password<input name="password" type="password" autoComplete={register ? "new-password" : "current-password"} minLength={register ? 8 : 1} required/></label>
      {error && <p role="alert">{error}</p>}
      <button className="primary" disabled={busy}>{register ? "Create account" : "Sign in"}</button>
    </form><button onClick={() => {setRegister(!register);setError("");}}>{register ? "Use existing account" : "Register"}</button>
  </section></main>;
}
