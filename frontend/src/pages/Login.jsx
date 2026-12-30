import { useState } from "react";

import { Button, Field, Notice } from "../components/ui.jsx";
import { api } from "../services/api.js";
import { sessionStore } from "../store/authStore.js";

export default function Login() {
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const signingUp = mode === "signup";

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const session = signingUp ? await api.register(email, password, name) : await api.login(email, password);
      sessionStore.set(session);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <main className="grid min-h-screen lg:grid-cols-[1fr_480px]">
      <section className="hidden flex-col justify-between border-r border-line p-12 lg:flex">
        <span className="condensed text-[19px] font-bold">marketing-driver</span>
        <div>
          <div aria-hidden className="mb-8 flex h-24 items-end gap-2">
            {[46, 80, 58, 96, 70, 88].map((h, i) => (
              <span key={h} className="w-4 rounded-full" style={{ height: `${h}%`, background: `var(--color-t${i + 1})` }} />
            ))}
          </div>
          <h1 className="condensed max-w-xl text-[44px]">Thirty agents make the video. You decide what gets posted.</h1>
          <p className="mt-4 max-w-md text-muted">
            Research, script, voiceover, edit and cover come out of the pipeline ready to review. Nothing goes out until you approve it.
          </p>
        </div>
        <p className="text-[13px] text-faint">Researcher, Competitor, Script & Hook, Video Gen, Editor, Approval</p>
      </section>

      <section className="flex items-center justify-center px-6 py-12">
        <form onSubmit={submit} className="flex w-full max-w-sm flex-col gap-4">
          <h2 className="condensed text-[28px]">{signingUp ? "Create your account" : "Sign in"}</h2>
          {signingUp && (
            <Field label="Name">
              <input value={name} onChange={(e) => setName(e.target.value)} required autoComplete="name" />
            </Field>
          )}
          <Field label="Email">
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
          </Field>
          <Field label="Password" hint={signingUp ? "At least 8 characters." : undefined}>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8}
                   autoComplete={signingUp ? "new-password" : "current-password"} />
          </Field>
          {error && <Notice tone="error">{error}</Notice>}
          <Button type="submit" variant="primary" busy={busy}>{signingUp ? "Create account" : "Sign in"}</Button>
          <button type="button" className="text-[14px] text-muted hover:text-text" onClick={() => { setMode(signingUp ? "signin" : "signup"); setError(null); }}>
            {signingUp ? "Already have an account? Sign in" : "New here? Create an account"}
          </button>
        </form>
      </section>
    </main>
  );
}
