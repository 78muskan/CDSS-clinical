import { useState } from "react";
import type { FormEvent } from "react";

import {
  FlaskConical,
  UserPlus,
  ArrowLeft,
  CheckCircle
} from "lucide-react";

import {
  api,
  getErrorMessage
} from "../services/api";

interface ResearcherSignupProps {
  onBack: () => void;
}

export default function ResearcherSignup({
  onBack
}: ResearcherSignupProps) {

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");

  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  async function register(event: FormEvent) {

    event.preventDefault();

    setError("");

    if (password.length < 6) {
      setError("Password must contain at least 6 characters.");
      return;
    }

    if (!/[0-9]/.test(password)) {
      setError("Password must include at least one digit (0-9).");
      return;
    }

    if (!/[^a-zA-Z0-9\s]/.test(password)) {
      setError("Password must include at least one special symbol, such as @, # or !.");
      return;
    }

    if (password !== confirmation) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);

    try {

      await api.post("/auth/register/researcher", {
        username: username.trim(),
        password,
        confirm_password: confirmation
      });

      setSuccess(true);

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setPassword("");
      setConfirmation("");
      setBusy(false);

    }

  }

  return (

    <main className="flex min-h-screen items-center justify-center bg-slate-950 p-6 text-white">

      <section className="w-full max-w-md rounded-3xl border border-slate-700 bg-slate-900 p-8 shadow-xl">

        <button
          type="button"
          disabled={busy}
          onClick={onBack}
          className="mb-6 flex items-center gap-2 text-sm text-teal-300"
        >
          <ArrowLeft size={16} />
          Back to login
        </button>

        <div className="mb-6 flex items-center gap-4">

          <div className="rounded-xl bg-teal-700 p-3">
            <FlaskConical size={28} />
          </div>

          <div>
            <h1 className="text-xl font-bold">
              Clinical AI
            </h1>
            <p className="text-sm text-teal-300">
              Researcher Registration
            </p>
          </div>

        </div>

        {success ? (

          <div className="space-y-5">

            <CheckCircle
              size={42}
              className="text-teal-400"
            />

            <h2 className="text-xl font-bold">
              Registration successful
            </h2>

            <p className="text-sm text-slate-300">
              Your account has been created.
              Please wait for administrator approval
              before signing in.
            </p>

            <button
              onClick={onBack}
              className="w-full rounded-xl bg-teal-600 p-3"
            >
              Return to login
            </button>

          </div>

        ) : (

          <form onSubmit={register} className="space-y-5">
            <div className="rounded-xl border border-slate-700 bg-slate-950 p-3 text-sm">
              <p className="mb-2 font-semibold">
                Password requirements
              </p>

              <p className={password.length >= 6 ? "text-green-400" : "text-slate-400"}>
                {password.length >= 6 ? "?" : "?"} At least 6 characters
              </p>

              <p className={/[0-9]/.test(password) ? "text-green-400" : "text-slate-400"}>
                {/[0-9]/.test(password) ? "?" : "?"} At least one digit
              </p>

              <p className={/[^a-zA-Z0-9\s]/.test(password) ? "text-green-400" : "text-slate-400"}>
                {/[^a-zA-Z0-9\s]/.test(password) ? "?" : "?"} At least one special symbol
              </p>

              <p className={password && password === confirmation ? "text-green-400" : "text-slate-400"}>
                {password && password === confirmation ? "?" : "?"} Passwords match
              </p>
            </div>


            <h2 className="text-2xl font-semibold">
              Create researcher account
            </h2>

            <div>

              <label htmlFor="researcher-signup-user" className="text-sm">
                Username
              </label>

              <input
                id="researcher-signup-user"
                autoComplete="username"
                required
                minLength={3}
                maxLength={40}
                pattern="[A-Za-z0-9_.-]+"
                value={username}
                onChange={e => setUsername(e.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-950 p-3"
              />

            </div>

            <div>

              <label htmlFor="researcher-signup-password" className="text-sm">
                Password
              </label>

              <input
                id="researcher-signup-password"
                type={visible ? "text" : "password"}
                autoComplete="new-password"
                required
                minLength={6}
                maxLength={128}
                value={password}
                onChange={e => setPassword(e.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-950 p-3"
              />

            </div>

            <div>

              <label htmlFor="researcher-signup-confirm" className="text-sm">
                Confirm password
              </label>

              <input
                id="researcher-signup-confirm"
                type={visible ? "text" : "password"}
                autoComplete="new-password"
                required
                minLength={6}
                maxLength={128}
                value={confirmation}
                onChange={e => setConfirmation(e.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-950 p-3"
              />

            </div>

            <label className="flex items-center gap-2 text-sm">

              <input
                type="checkbox"
                checked={visible}
                onChange={e => setVisible(e.target.checked)}
              />

              Show password

            </label>

            <p className="text-xs text-slate-400">
              Use at least 6 characters, one digit and one special symbol.
              Administrator approval is required.
            </p>

            {error && (

              <p role="alert" className="text-sm text-red-300">
                {error}
              </p>

            )}

            <button
              type="submit"
              disabled={busy}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-600 p-3 font-semibold disabled:opacity-50"
            >

              <UserPlus size={18} />

              {busy ? "Registering..." : "Create account"}

            </button>

          </form>

        )}

        <p className="mt-8 text-center text-xs text-slate-400">
          Academic research prototype.
          Use synthetic or de-identified clinical data only.
        </p>

      </section>

    </main>

  );

}
