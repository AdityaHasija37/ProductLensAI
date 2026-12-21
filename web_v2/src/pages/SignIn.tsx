import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { confirmSignIn, sendSignInLink, useSession } from "../auth";
import { ButtonLink, ErrorState, Field, Link, Skeleton } from "../components/ui";
import { api, navigate, useLoad } from "../lib";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function SignInPage() {
  const [config, configError, reload] = useLoad(() => api.config(), []);
  const session = useSession();
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sentTo, setSentTo] = useState<string | null>(null);

  useEffect(() => {
    document.title = "Sign in · ProductLens AI";
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const value = email.trim();
    if (!EMAIL_RE.test(value)) {
      setError("Enter a valid email address.");
      document.getElementById("email")?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await sendSignInLink(value);
      setSentTo(value);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (configError) return <div className="wrap page"><ErrorState message={configError} retry={reload} /></div>;
  if (!config) return <div className="wrap page read"><Skeleton lines={4} /></div>;

  return (
    <div className="wrap page read stack-lg">
      <div className="stack-sm">
        <div className="eyebrow">Account</div>
        <h1 className="h1">Sign in</h1>
        <p className="muted">
          An account keeps your drafts and finalized briefs across devices and lets you share a finalized brief with a
          read-only link. It's optional: everything else works without one.
        </p>
      </div>

      {!config.accounts.enabled ? (
        <div className="callout callout-info" role="note">
          Accounts aren't switched on for this preview. Your work is saved in this browser instead.{" "}
          <Link to="/research">Go to My Research</Link>
        </div>
      ) : session ? (
        <div className="card stack">
          <p>You're signed in as <strong>{session.user.email}</strong>.</p>
          <div><ButtonLink to="/research">Go to My Research</ButtonLink></div>
        </div>
      ) : sentTo ? (
        <div className="card stack" role="status">
          <h2 className="h3">Check your email</h2>
          <p>We sent a sign-in link to <strong>{sentTo}</strong>. Open it on this device to finish signing in.</p>
          <p className="small muted">
            It can take a minute to arrive, so check spam too. This free setup can only send a few sign-in emails each
            hour, so if nothing arrives, please wait a while before asking for another.
          </p>
          <div><button className="btn btn-ghost btn-sm" onClick={() => setSentTo(null)}>Use a different email</button></div>
        </div>
      ) : (
        <form className="card stack" onSubmit={submit} noValidate>
          <Field id="email" label="Email" hint="We'll email you a link. No password needed." error={error || undefined}>
            <input id="email" className="input" type="email" autoComplete="email" inputMode="email" maxLength={254}
              value={email} aria-invalid={!!error} aria-describedby={error ? "email-error" : "email-hint"}
              onChange={(e) => { setEmail(e.target.value); setError(null); }} />
          </Field>
          <div><button className="btn btn-primary" type="submit" disabled={busy}>{busy ? "Sending…" : "Email me a sign-in link"}</button></div>
          <p className="small subtle">
            Your email is used only to sign you in. Saved research is visible only to you unless you create a share link.
          </p>
        </form>
      )}
    </div>
  );
}

/** Opened from the email link: /auth/confirm?token_hash=…&type=email */
export function AuthConfirmPage() {
  const [error, setError] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    document.title = "Signing in · ProductLens AI";
    if (started.current) return;
    started.current = true;
    const params = new URLSearchParams(location.search);
    const hash = new URLSearchParams(location.hash.slice(1));
    const tokenHash = params.get("token_hash");
    const type = params.get("type") || "email";
    history.replaceState(null, "", "/auth/confirm"); // keep the one-time token out of history
    if (!tokenHash) {
      setError(hash.get("error_description") || "This sign-in link is incomplete.");
      return;
    }
    api
      .config()
      .then(() => confirmSignIn(tokenHash, type))
      .then(() => navigate("/research", { replace: true }))
      .catch((e: Error) => setError(e.message || "This sign-in link didn't work."));
  }, []);

  return (
    <div className="wrap page read stack">
      {error ? (
        <>
          <h1 className="h1">That link didn't work</h1>
          <p className="muted">{error.replace(/[.!]?$/, ".")} Sign-in links work once and expire after a short time.</p>
          <div><ButtonLink to="/signin">Get a new link</ButtonLink></div>
        </>
      ) : (
        <>
          <h1 className="h1">Signing you in…</h1>
          <Skeleton lines={2} />
        </>
      )}
    </div>
  );
}
