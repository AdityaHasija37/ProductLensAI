"""Accounts: sign-in checks, saved research and share links.

Browsers only talk to Supabase to sign in. Every read and write of saved research goes through this server:
it checks the visitor's access token with Supabase Auth, then reads and writes with the secret key, always
filtered by that visitor's user id. The tables refuse direct access from browsers (see supabase/migrations).

Configuration (environment, server-side only):
  SUPABASE_URL               https://<project-ref>.supabase.co
  SUPABASE_PUBLISHABLE_KEY   public key, sent to the browser for sign-in requests only
  SUPABASE_SECRET_KEY        secret key, never leaves the server, never logged
"""

import json
import re
import secrets
import ssl
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from hashlib import sha256

from engine.brief import hash_ok, seal

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{24,64}$")
MAX_ITEMS_PER_USER = 50
MAX_ACTIVE_SHARES_PER_USER = 20
WRITES_PER_HOUR = 120
TOKEN_CACHE_SECONDS = 60


class AccountError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------- configuration

class SupabaseConfig:
    def __init__(self, url, publishable_key, secret_key):
        self.url = url.rstrip("/")
        self.publishable_key = publishable_key
        self.secret_key = secret_key

    @classmethod
    def from_env(cls, env):
        url, pub, sec = (env.get(k, "").strip() for k in
                         ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY"))
        if not (url and pub and sec):
            return None
        if not re.match(r"^https://[a-z0-9-]+\.supabase\.(co|in)$", url.rstrip("/")):
            raise ValueError("SUPABASE_URL must look like https://<project-ref>.supabase.co")
        if pub.startswith("sb_secret_") or pub == sec:
            # the publishable key is sent to every browser: refuse to start rather than leak the secret key
            raise ValueError("SUPABASE_PUBLISHABLE_KEY holds a secret key; use the publishable (sb_publishable_...) key")
        if sec.startswith("sb_publishable_"):
            raise ValueError("SUPABASE_SECRET_KEY holds the publishable key; use the secret (sb_secret_...) key")
        return cls(url, pub, sec)

    def public(self):
        """What the browser may know: the project URL and the publishable key."""
        return {"url": self.url, "publishable_key": self.publishable_key}


def urllib_http(method, url, headers, body=None, timeout=15):
    """Blocking JSON HTTP call. Returns (status, parsed JSON or None)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else None
        except ValueError:
            return e.code, None
    except (urllib.error.URLError, OSError, ValueError):   # network down, timeout, or a reply that is not JSON
        return 599, None


# ---------------------------------------------------------------- sign-in check

class SupabaseAuth:
    """Checks an access token by asking Supabase Auth who it belongs to. Results are cached briefly."""

    def __init__(self, config, http=urllib_http, clock=time.monotonic):
        self.config, self.http, self.clock = config, http, clock
        self.cache, self.lock = {}, threading.Lock()

    def user(self, token):
        if not token or len(token) > 4096:
            raise AccountError(401, "sign in to continue")
        key = sha256(token.encode()).hexdigest()
        with self.lock:
            hit = self.cache.get(key)
            if hit and hit[0] > self.clock():
                return hit[1]
        status, body = self.http("GET", f"{self.config.url}/auth/v1/user",
                                 {"apikey": self.config.publishable_key, "Authorization": f"Bearer {token}"})
        if status >= 500:
            raise AccountError(503, "the sign-in service is not responding; try again shortly")
        if status != 200 or not isinstance(body, dict) or not UUID_RE.match(str(body.get("id", ""))):
            raise AccountError(401, "your sign-in has expired; sign in again")
        user = {"id": body["id"], "email": body.get("email") or ""}
        with self.lock:
            if len(self.cache) > 5000:
                self.cache.clear()
            self.cache[key] = (self.clock() + TOKEN_CACHE_SECONDS, user)
        return user

    def forget(self, token):
        with self.lock:
            self.cache.pop(sha256((token or "").encode()).hexdigest(), None)

    def delete_user(self, uid):
        """Delete the sign-in account itself (Auth admin API, secret key). Saved research is deleted first by the
        caller; the tables also reference auth.users with ON DELETE CASCADE."""
        if not UUID_RE.match(uid or ""):
            raise AccountError(400, "bad user id")
        key = self.config.secret_key
        headers = {"apikey": key}
        if not key.startswith("sb_secret_"):
            headers["Authorization"] = f"Bearer {key}"
        status, _ = self.http("DELETE", f"{self.config.url}/auth/v1/admin/users/{uid}", headers)
        if status not in (200, 204, 404):
            raise AccountError(502, "the sign-in service could not delete the account; try again")


# ---------------------------------------------------------------- storage

class SupabaseRepo:
    """Saved research in Supabase Postgres, through the Data API with the secret key."""

    LIST_FIELDS = "id,kind,title,status,example_id,created_at,updated_at"

    def __init__(self, config, http=urllib_http):
        self.config, self.http = config, http

    def _headers(self, prefer=None):
        h = {"apikey": self.config.secret_key, "Content-Type": "application/json"}
        if not self.config.secret_key.startswith("sb_secret_"):   # legacy service_role JWT also needs Bearer
            h["Authorization"] = f"Bearer {self.config.secret_key}"
        if prefer:
            h["Prefer"] = prefer
        return h

    def _call(self, method, path, body=None, prefer=None):
        status, data = self.http(method, f"{self.config.url}/rest/v1/{path}", self._headers(prefer), body)
        if status >= 400:
            raise AccountError(502, "the database could not complete the request")
        return data

    def list_research(self, uid):
        return self._call("GET", f"research?select={self.LIST_FIELDS}&user_id=eq.{uid}&order=updated_at.desc") or []

    def get_research(self, uid, rid):
        rows = self._call("GET", f"research?select=*&id=eq.{rid}&user_id=eq.{uid}") or []
        return rows[0] if rows else None

    def insert_research(self, uid, row):
        rows = self._call("POST", "research", dict(row, user_id=uid), prefer="return=representation")
        return rows[0]

    def update_research(self, uid, rid, fields):
        rows = self._call("PATCH", f"research?id=eq.{rid}&user_id=eq.{uid}", fields, prefer="return=representation")
        return rows[0] if rows else None

    def delete_research(self, uid, rid):
        rows = self._call("DELETE", f"research?id=eq.{rid}&user_id=eq.{uid}", prefer="return=representation")
        return bool(rows)

    def insert_share(self, uid, rid, token):
        rows = self._call("POST", "shares", {"token": token, "research_id": rid, "user_id": uid},
                          prefer="return=representation")
        return rows[0]

    def list_shares(self, uid, rid=None):
        q = f"shares?select=token,research_id,created_at&user_id=eq.{uid}&revoked_at=is.null&order=created_at.desc"
        if rid:
            q += f"&research_id=eq.{rid}"
        return self._call("GET", q) or []

    def revoke_share(self, uid, token):
        rows = self._call("PATCH", f"shares?token=eq.{token}&user_id=eq.{uid}&revoked_at=is.null",
                          {"revoked_at": now_iso()}, prefer="return=representation")
        return bool(rows)

    def delete_all(self, uid):
        self._call("DELETE", f"shares?user_id=eq.{uid}")
        self._call("DELETE", f"research?user_id=eq.{uid}")

    def get_shared(self, token):
        rows = self._call("GET", f"shares?select=created_at,research(kind,status,brief)&token=eq.{token}"
                                 "&revoked_at=is.null") or []
        if not rows or not rows[0].get("research"):
            return None
        return {"shared_at": rows[0]["created_at"], **rows[0]["research"]}


class MemoryRepo:
    """Same interface, kept in memory. Used by tests and by local development without Supabase."""

    def __init__(self):
        self.research, self.shares, self.lock = {}, {}, threading.Lock()

    def list_research(self, uid):
        rows = [r for r in self.research.values() if r["user_id"] == uid]
        rows.sort(key=lambda r: r["updated_at"], reverse=True)
        return [{k: r[k] for k in SupabaseRepo.LIST_FIELDS.split(",")} for r in rows]

    def get_research(self, uid, rid):
        r = self.research.get(rid)
        return dict(r) if r and r["user_id"] == uid else None

    def insert_research(self, uid, row):
        with self.lock:
            t = now_iso()
            r = {"id": str(uuid.uuid4()), "user_id": uid, "request": None, "brief": None, "example_id": None,
                 "created_at": t, "updated_at": t, **row}
            self.research[r["id"]] = r
            return dict(r)

    def update_research(self, uid, rid, fields):
        with self.lock:
            r = self.research.get(rid)
            if not r or r["user_id"] != uid:
                return None
            r.update(fields, updated_at=now_iso())
            return dict(r)

    def delete_research(self, uid, rid):
        with self.lock:
            r = self.research.get(rid)
            if not r or r["user_id"] != uid:
                return False
            del self.research[rid]
            for t in [t for t, s in self.shares.items() if s["research_id"] == rid]:
                del self.shares[t]
            return True

    def insert_share(self, uid, rid, token):
        s = {"token": token, "research_id": rid, "user_id": uid, "created_at": now_iso(), "revoked_at": None}
        self.shares[token] = s
        return dict(s)

    def list_shares(self, uid, rid=None):
        return [{"token": s["token"], "research_id": s["research_id"], "created_at": s["created_at"]}
                for s in self.shares.values()
                if s["user_id"] == uid and not s["revoked_at"] and (rid is None or s["research_id"] == rid)]

    def revoke_share(self, uid, token):
        s = self.shares.get(token)
        if not s or s["user_id"] != uid or s["revoked_at"]:
            return False
        s["revoked_at"] = now_iso()
        return True

    def delete_all(self, uid):
        with self.lock:
            for t in [t for t, s in self.shares.items() if s["user_id"] == uid]:
                del self.shares[t]
            for r in [r for r, row in self.research.items() if row["user_id"] == uid]:
                del self.research[r]

    def get_shared(self, token):
        s = self.shares.get(token)
        if not s or s["revoked_at"]:
            return None
        r = self.research.get(s["research_id"])
        return {"shared_at": s["created_at"], "kind": r["kind"], "status": r["status"], "brief": r["brief"]} if r else None


# ---------------------------------------------------------------- rules

def is_finalized_example(brief, examples):
    """True if `brief` is an example brief finalized by finalize_brief and otherwise unchanged.
    While live research is locked, these are the only briefs a visitor can save or share, so arbitrary
    content can never be stored or published under this site's address."""
    if not isinstance(brief, dict) or not hash_ok(brief):
        return None
    meta = brief.get("meta") or {}
    if meta.get("status") != "finalized" or not isinstance(brief.get("review"), dict):
        return None
    draft = json.loads(json.dumps(brief))
    draft["meta"]["status"] = "needs_review"
    draft["review"] = None
    sha = seal(draft)["sha256"]
    for slug, ex in examples.items():
        if ex["sha256"] == sha:
            return slug
    return None


class WriteLimiter:
    def __init__(self, per_hour=WRITES_PER_HOUR, clock=time.monotonic):
        self.per_hour, self.clock, self.hits, self.lock = per_hour, clock, {}, threading.Lock()

    def check(self, uid):
        t = self.clock()
        with self.lock:
            recent = [x for x in self.hits.get(uid, []) if t - x < 3600]
            if len(recent) >= self.per_hour:
                raise AccountError(429, "too many changes in the last hour; try again later")
            recent.append(t)
            self.hits[uid] = recent


def new_share_token():
    return secrets.token_urlsafe(24)
