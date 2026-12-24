// Email-link sign-in with Supabase Auth, using plain fetch (no extra library).
//
// The browser only talks to Supabase to sign in: it sends the email, exchanges the link for a session and
// refreshes it. Every read and write of saved research goes to our own server with the access token, and the
// server checks that token with Supabase before touching any data.

import { useSyncExternalStore } from "react";

export interface Session {
  access_token: string;
  refresh_token: string;
  expires_at: number; // seconds since epoch
  user: { id: string; email: string };
}

interface AuthConfig {
  url: string;
  publishable_key: string;
}

const KEY = "productlens.v2.session";
const listeners = new Set<() => void>();
let config: AuthConfig | null = null;
let session: Session | null = load();
let refreshing: Promise<Session | null> | null = null;

function load(): Session | null {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) || "null");
    return s && typeof s.access_token === "string" && typeof s.refresh_token === "string" ? s : null;
  } catch {
    return null;
  }
}

function store(s: Session | null) {
  session = s;
  try {
    if (s) localStorage.setItem(KEY, JSON.stringify(s));
    else localStorage.removeItem(KEY);
  } catch {
    /* storage blocked: keep the session for this visit only */
  }
  listeners.forEach((l) => l());
}

window.addEventListener("storage", (e) => {
  if (e.key === KEY) {
    session = load();
    listeners.forEach((l) => l());
  }
});

export function configureAuth(c: AuthConfig | null) {
  config = c;
  listeners.forEach((l) => l());
}

export function authEnabled() {
  return !!config;
}

export class AuthError extends Error {}

async function gotrue(path: string, body: unknown, token?: string): Promise<any> {
  if (!config) throw new AuthError("Accounts are not switched on for this site.");
  let r: Response;
  try {
    r = await fetch(`${config.url}/auth/v1/${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        apikey: config.publishable_key,
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    });
  } catch {
    throw new AuthError("Couldn't reach the sign-in service. Check your connection and try again.");
  }
  const text = await r.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    /* not JSON */
  }
  if (!r.ok) {
    if (r.status === 429) throw new AuthError("Too many sign-in emails were sent recently. Please wait a while and try again.");
    const msg = data?.msg || data?.error_description || data?.message;
    throw new AuthError(msg ? String(msg) : `Sign-in failed (${r.status}).`);
  }
  return data;
}

function toSession(d: any): Session {
  if (!d?.access_token || !d?.refresh_token || !d?.user?.id) throw new AuthError("The sign-in service sent an unexpected reply.");
  const expires_at = typeof d.expires_at === "number" ? d.expires_at : Math.floor(Date.now() / 1000) + (d.expires_in || 3600);
  return { access_token: d.access_token, refresh_token: d.refresh_token, expires_at, user: { id: d.user.id, email: d.user.email || "" } };
}

// PKCE: the link in the email carries a one-time code that is useless without this browser's secret verifier,
// so a leaked or forwarded link can't sign anyone else in. The verifier never leaves this browser.
const PKCE_KEY = "productlens.v2.pkce";

function base64url(bytes: Uint8Array) {
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function pkcePair() {
  const verifier = base64url(crypto.getRandomValues(new Uint8Array(48)));
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return { verifier, challenge: base64url(digest) };
}

/** Email a one-time sign-in link. Supabase's default email works: the link returns to /auth/confirm here. */
export async function sendSignInLink(email: string) {
  const { verifier, challenge } = await pkcePair();
  try {
    localStorage.setItem(PKCE_KEY, verifier);
  } catch {
    throw new AuthError("This browser is blocking storage, which sign-in needs. Allow site data and try again.");
  }
  const redirect = encodeURIComponent(`${location.origin}/auth/confirm`);
  await gotrue(`otp?redirect_to=${redirect}`, { email, create_user: true, code_challenge: challenge, code_challenge_method: "s256" });
}

/** What the email link brought back in the address. */
export type SignInReturn =
  | { kind: "code"; code: string }
  | { kind: "token_hash"; tokenHash: string; type: string }
  | { kind: "session"; data: Record<string, unknown> }
  | { kind: "error"; message: string }
  | { kind: "none" };

export function readSignInReturn(search: string, hash: string): SignInReturn {
  const q = new URLSearchParams(search);
  const h = new URLSearchParams(hash.replace(/^#/, ""));
  const err = q.get("error_description") || h.get("error_description") || q.get("error") || h.get("error");
  if (err) return { kind: "error", message: err.replace(/\+/g, " ") };
  if (q.get("code")) return { kind: "code", code: q.get("code")! };
  if (q.get("token_hash")) return { kind: "token_hash", tokenHash: q.get("token_hash")!, type: q.get("type") || "email" };
  if (h.get("access_token") && h.get("refresh_token")) {
    return { kind: "session", data: { access_token: h.get("access_token"), refresh_token: h.get("refresh_token"),
      expires_in: Number(h.get("expires_in") || 3600), expires_at: h.get("expires_at") ? Number(h.get("expires_at")) : undefined } };
  }
  return { kind: "none" };
}

async function fetchUser(accessToken: string) {
  if (!config) throw new AuthError("Accounts are not switched on for this site.");
  const r = await fetch(`${config.url}/auth/v1/user`, { headers: { apikey: config.publishable_key, Authorization: `Bearer ${accessToken}` } });
  if (!r.ok) throw new AuthError("This sign-in link didn't work.");
  return r.json();
}

/** Finish sign-in from whatever the email link brought back. */
export async function confirmSignIn(ret: SignInReturn) {
  let data: any;
  if (ret.kind === "code") {
    const verifier = localStorage.getItem(PKCE_KEY);
    if (!verifier) throw new AuthError("Open the link in the same browser you asked for it from.");
    data = await gotrue("token?grant_type=pkce", { auth_code: ret.code, code_verifier: verifier });
    localStorage.removeItem(PKCE_KEY);
  } else if (ret.kind === "token_hash") {
    // used only if the project's email template is customised to link here with {{ .TokenHash }}
    try {
      data = await gotrue("verify", { type: ret.type === "magiclink" ? "magiclink" : "email", token_hash: ret.tokenHash });
    } catch (e) {
      if (ret.type !== "email") throw e;
      data = await gotrue("verify", { type: "magiclink", token_hash: ret.tokenHash });
    }
  } else if (ret.kind === "session") {
    data = { ...ret.data, user: await fetchUser(String(ret.data.access_token)) };
  } else if (ret.kind === "error") {
    throw new AuthError(ret.message);
  } else {
    throw new AuthError("This sign-in link is incomplete.");
  }
  store(toSession(data));
}

async function refresh(): Promise<Session | null> {
  const s = session;
  if (!s) return null;
  try {
    const d = await gotrue("token?grant_type=refresh_token", { refresh_token: s.refresh_token });
    const next = toSession(d);
    store(next);
    return next;
  } catch (e) {
    // A network error keeps the session (we can try again later); a refused refresh token ends it.
    if (e instanceof AuthError && /reach the sign-in service/.test(e.message)) return s;
    store(null);
    return null;
  }
}

/** A current access token, refreshed first if it expires within a minute. */
export async function accessToken(force = false): Promise<string | null> {
  if (!session || !config) return null;
  if (force || session.expires_at - Date.now() / 1000 < 60) {
    refreshing ??= refresh().finally(() => (refreshing = null));
    return (await refreshing)?.access_token ?? null;
  }
  return session.access_token;
}

/** Forget the session in this browser without calling Supabase (used after the account is deleted). */
export function clearSession() {
  store(null);
}

export async function signOut() {
  const s = session;
  store(null);
  if (s && config) {
    try {
      await gotrue("logout", {}, s.access_token);
    } catch {
      /* already signed out locally; the server copy expires on its own */
    }
  }
}

export function useSession(): Session | null {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => (config ? session : null),
  );
}
