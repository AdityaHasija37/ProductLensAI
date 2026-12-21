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

/** Email a one-time sign-in link. The link opens /auth/confirm on this site. */
export async function sendSignInLink(email: string) {
  await gotrue("otp", { email, create_user: true });
}

/** Exchange the token from the email link for a session. */
export async function confirmSignIn(tokenHash: string, type: string) {
  let data;
  try {
    data = await gotrue("verify", { type: type === "magiclink" ? "magiclink" : "email", token_hash: tokenHash });
  } catch (e) {
    if (type !== "email") throw e;
    data = await gotrue("verify", { type: "magiclink", token_hash: tokenHash }); // older projects use this type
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
