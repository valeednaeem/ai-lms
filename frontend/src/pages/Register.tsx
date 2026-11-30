import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";

export function Register() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await register(email, password);
      navigate("/dashboard");
    } catch {
      setError("Registration failed. The email may already be registered.");
      setBusy(false);
    }
  }

  return (
    <section className="mx-auto max-w-xl px-5 py-32">
      <div className="card p-8">
        <p className="eyebrow mb-3">Student Portal</p>
        <h1 className="display text-3xl font-medium tracking-[-0.03em]">Create your account</h1>
        <p className="mt-3 text-sm text-slate">Start learning AI by building — free courses available.</p>
        <form className="mt-8 space-y-4" onSubmit={onSubmit}>
          <div>
            <label className="eyebrow mb-2 block" htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-transparent"
              placeholder="you@ai.edu"
            />
          </div>
          <div>
            <label className="eyebrow mb-2 block" htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-transparent"
              placeholder="••••••••"
            />
          </div>
          {error ? <p className="text-sm text-ember">{error}</p> : null}
          <button type="submit" disabled={busy} className="btn btn-primary w-full disabled:opacity-50">
            {busy ? "Creating account…" : "Create account"}
          </button>
        </form>
        <p className="mt-6 text-center font-mono text-[11px] uppercase tracking-[0.14em] text-slate">
          Already registered? <Link to="/login" className="text-lime">Sign in</Link>
        </p>
      </div>
    </section>
  );
}
