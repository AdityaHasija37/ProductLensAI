// API client, client-side router, and the browser-only "My Research" store.

import { useEffect, useState, useSyncExternalStore } from "react";
import { accessToken, configureAuth, signOut } from "./auth";
import type { Brief, Config, ExampleSummary, ResearchRequest, SavedItem, ShareLink } from "./types";

// ---------------------------------------------------------------- API

export class ApiError extends Error {
  constructor(message: string, public status = 0) {
    super(message);
  }
}

const OFFLINE = "Couldn't reach ProductLens. Check your connection and try again.";

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let r: Response;
  try {
    r = await fetch(path, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers || {}) } });
  } catch {
    throw new ApiError(OFFLINE, 0);
  }
  const text = await r.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    /* not JSON */
  }
  if (!r.ok) {
    const d = data as { detail?: string; error?: string } | null;
    throw new ApiError(d?.detail || d?.error || `Request failed (${r.status})`, r.status);
  }
  return data as T;
}

let configPromise: Promise<Config> | null = null;

export const api = {
  /** Loaded once per visit; also switches sign-in on when the server has accounts set up. */
  config: () =>
    (configPromise ??= call<Config>("/v2/api/config").then(
      (c) => {
        configureAuth(c.accounts?.enabled ? { url: c.accounts.url, publishable_key: c.accounts.publishable_key } : null);
        return c;
      },
      (e) => {
        configPromise = null;
        throw e;
      },
    )),
  shared: (token: string) => call<{ shared_at: string; brief: Brief }>(`/v2/api/shared/${encodeURIComponent(token)}`),
  examples: () => call<ExampleSummary[]>("/v2/api/examples"),
  example: (id: string) => call<Brief>(`/v2/api/examples/${encodeURIComponent(id)}`),
  validate: (req: ResearchRequest) =>
    call<{ valid: boolean; error?: string; request?: ResearchRequest; live: Config["live"] }>(
      "/v2/api/research/validate",
      { method: "POST", body: JSON.stringify(req) },
    ),
  finalize: (id: string, body: { reviewer: string; review_seconds: number; acknowledgements: Record<string, string> }) =>
    call<Brief>(`/v2/api/examples/${encodeURIComponent(id)}/finalize`, { method: "POST", body: JSON.stringify(body) }),
  async render(brief: Brief, name: "brief.md" | "brief.html" | "brief.json"): Promise<Blob> {
    let r: Response;
    try {
      r = await fetch(`/v2/api/render/${name}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(brief),
      });
    } catch {
      throw new ApiError(OFFLINE, 0);
    }
    if (!r.ok) throw new ApiError("Could not prepare the download");
    return r.blob();
  },
};

// Signed-in calls: our server checks the token with Supabase, then reads or writes only this visitor's items.
async function authed<T>(path: string, init?: RequestInit): Promise<T> {
  for (const force of [false, true]) {
    const token = await accessToken(force);
    if (!token) break;
    try {
      return await call<T>(path, { ...init, headers: { Authorization: `Bearer ${token}` } });
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 401)) throw e;
    }
  }
  await signOut();
  throw new ApiError("Your sign-in has expired. Please sign in again.", 401);
}

export const me = {
  deleteAccount: () => authed<{ deleted: boolean }>("/v2/api/me", { method: "DELETE", body: JSON.stringify({ confirm: true }) }),
  list: () => authed<SavedItem[]>("/v2/api/me/research"),
  get: (id: string) => authed<SavedItem>(`/v2/api/me/research/${encodeURIComponent(id)}`),
  saveDraft: (request: ResearchRequest) =>
    authed<SavedItem>("/v2/api/me/research", { method: "POST", body: JSON.stringify({ kind: "draft", request }) }),
  updateDraft: (id: string, request: ResearchRequest) =>
    authed<SavedItem>(`/v2/api/me/research/${encodeURIComponent(id)}`, { method: "PUT", body: JSON.stringify({ kind: "draft", request }) }),
  saveBrief: (brief: Brief) =>
    authed<SavedItem>("/v2/api/me/research", { method: "POST", body: JSON.stringify({ kind: "brief", brief }) }),
  remove: (id: string) => authed<{ deleted: boolean }>(`/v2/api/me/research/${encodeURIComponent(id)}`, { method: "DELETE" }),
  shares: (id: string) => authed<ShareLink[]>(`/v2/api/me/research/${encodeURIComponent(id)}/shares`),
  share: (id: string) => authed<ShareLink>(`/v2/api/me/research/${encodeURIComponent(id)}/shares`, { method: "POST" }),
  revoke: (token: string) => authed<{ revoked: boolean }>(`/v2/api/me/shares/${encodeURIComponent(token)}`, { method: "DELETE" }),
};

/** Load data once; returns [data, error, reload]. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]): [T | null, string | null, () => void] {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [n, setN] = useState(0);
  useEffect(() => {
    let live = true;
    setError(null);
    fn().then(
      (d) => live && setData(d),
      (e: Error) => live && setError(e.message || "Something went wrong"),
    );
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, n]);
  return [data, error, () => setN((x) => x + 1)];
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------------------------------------------------------------- router

const listeners = new Set<() => void>();
window.addEventListener("popstate", () => listeners.forEach((l) => l()));

export function navigate(to: string, opts?: { replace?: boolean }) {
  if (to === location.pathname + location.search) return;
  if (opts?.replace) history.replaceState(null, "", to);
  else history.pushState(null, "", to);
  window.scrollTo(0, 0);
  listeners.forEach((l) => l());
}

export function usePath(): string {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => location.pathname,
  );
}

// ---------------------------------------------------------------- My Research (this browser only)

export type ItemStatus = "draft" | "needs_review" | "finalized";

export interface ResearchItem {
  id: string;
  title: string;
  status: ItemStatus;
  updated: string;
  request?: ResearchRequest;
  exampleId?: string;
  brief?: Brief;
}

const KEY = "productlens.v2.research";
const storeListeners = new Set<() => void>();
let cache: ResearchItem[] | null = null;

function read(): ResearchItem[] {
  if (cache) return cache;
  try {
    const v = JSON.parse(localStorage.getItem(KEY) || "[]");
    cache = Array.isArray(v) ? v : [];
  } catch {
    cache = [];
  }
  return cache!;
}

function write(items: ResearchItem[]) {
  cache = items;
  try {
    localStorage.setItem(KEY, JSON.stringify(items));
  } catch {
    /* storage full or blocked: keep in memory for this visit */
  }
  storeListeners.forEach((l) => l());
}

window.addEventListener("storage", (e) => {
  if (e.key === KEY) {
    cache = null;
    storeListeners.forEach((l) => l());
  }
});

export const research = {
  list: read,
  get: (id: string) => read().find((i) => i.id === id),
  save(item: ResearchItem) {
    write([item, ...read().filter((i) => i.id !== item.id)]);
  },
  remove(id: string) {
    write(read().filter((i) => i.id !== id));
  },
  newId: () => Math.random().toString(36).slice(2, 10),
};

export function useResearch(): ResearchItem[] {
  return useSyncExternalStore(
    (cb) => {
      storeListeners.add(cb);
      return () => storeListeners.delete(cb);
    },
    read,
  );
}

// ---------------------------------------------------------------- formatting

export function fmtDate(iso: string): string {
  // A plain YYYY-MM-DD is a calendar date, not a UTC instant: build it in local time so it never shifts a day.
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  const d = m ? new Date(+m[1], +m[2] - 1, +m[3]) : new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export function fmtDateTime(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, { year: "numeric", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
}

const FLAG_TEXT: [RegExp, (m: RegExpMatchArray) => string][] = [
  [/^number_not_in_quote:(.+)$/, (m) => `The number ${m[1]} does not appear in the cited quote.`],
  [/^evidence_failed_checks$/, () => "A cited quote failed the exact-match check against its page."],
  [/^semantic_contradicts$/, () => "The semantic check found that the source says otherwise."],
  [/^semantic_unrelated$/, () => "The semantic check found the quote does not address this claim."],
  [/^partial_support$/, () => "The quote supports only part of this claim."],
  [/^no_evidence_cited$/, () => "No evidence was cited."],
  [/^not_semantically_checked$/, () => "This claim was not semantically checked."],
  [/^no_verified_basis$/, () => "None of the evidence it builds on passed the checks."],
  [/^unknown_evidence:(.+)$/, (m) => `It cites evidence that does not exist (${m[1]}).`],
  [/^quote_not_in_page$/, () => "The quote was not found word for word on the page."],
  [/^date_in_future$/, () => "The publication date is after the date the page was read."],
  [/^question_out_of_range$/, () => "The quote was tied to a research question that does not exist."],
];

/** Only http(s) links are ever rendered as hrefs. */
export function safeUrl(url: string): string | undefined {
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.href : undefined;
  } catch {
    return undefined;
  }
}

export function flagText(flag: string): string {
  for (const [re, f] of FLAG_TEXT) {
    const m = flag.match(re);
    if (m) return f(m);
  }
  return flag;
}
