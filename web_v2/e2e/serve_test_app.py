"""TEST-ONLY servers for the Playwright end-to-end tests. Never used in production.

  127.0.0.1:8782  the 2.0 app, accounts off, academic demo mounted (what the public preview runs today)
  127.0.0.1:8783  the 2.0 app with accounts on, an in-memory store, and the fake sign-in service below
  127.0.0.1:8791  a fake Supabase Auth: instead of emailing a sign-in link it keeps it, and the tests read it
                  from GET /test/last-link?email=...

No real Supabase project, email or network service is contacted. Started by playwright.config.ts.
"""

import json
import secrets
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

from app_v2.accounts import MemoryRepo, SupabaseAuth, SupabaseConfig  # noqa: E402
from app_v2.main import create_app  # noqa: E402

APP_PORT, ACCOUNTS_PORT, AUTH_PORT = 8782, 8783, 8791
PUBLISHABLE = "sb_publishable_e2e"
links, sessions, refresh_tokens, users = {}, {}, {}, {}
lock = threading.Lock()


class FakeAuth(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, status, body=None):
        data = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "apikey, authorization, content-type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.reply(204)

    def new_session(self, email):
        with lock:
            uid = users.setdefault(email, str(uuid.uuid4()))
            at, rt = secrets.token_urlsafe(32), secrets.token_urlsafe(16)
            sessions[at] = {"id": uid, "email": email}
            refresh_tokens[rt] = email
        return {"access_token": at, "refresh_token": rt, "expires_in": 3600, "expires_at": int(time.time()) + 3600,
                "token_type": "bearer", "user": {"id": uid, "email": email}}

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/auth/v1/user":
            u = sessions.get(self.headers.get("Authorization", "")[7:])
            return self.reply(200, dict(u, role="authenticated")) if u else self.reply(401, {"msg": "invalid JWT"})
        if url.path == "/test/last-link":
            email = parse_qs(url.query).get("email", [""])[0]
            return self.reply(200, {"link": links.get(email)})
        self.reply(404, {"msg": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.headers.get("apikey") != PUBLISHABLE:
            return self.reply(401, {"msg": "No API key found in request"})
        path = self.path
        if path == "/auth/v1/otp":
            token_hash = secrets.token_hex(20)
            with lock:
                links[body["email"]] = f"/auth/confirm?token_hash={token_hash}&type=email"
                links[token_hash] = body["email"]
            return self.reply(200, {})
        if path == "/auth/v1/verify":
            with lock:
                email = links.pop(body.get("token_hash", ""), None)
            if not email or body.get("type") not in ("email", "magiclink"):
                return self.reply(403, {"msg": "Email link is invalid or has expired"})
            return self.reply(200, self.new_session(email))
        if path.startswith("/auth/v1/token?grant_type=refresh_token"):
            with lock:
                email = refresh_tokens.pop(body.get("refresh_token"), None)
            return self.reply(200, self.new_session(email)) if email else self.reply(400, {"msg": "Invalid Refresh Token"})
        if path == "/auth/v1/logout":
            with lock:
                sessions.pop(self.headers.get("Authorization", "")[7:], None)
            return self.reply(204)
        self.reply(404, {"msg": "not found"})


def server(app, port):
    return uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))


def main():
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", AUTH_PORT), FakeAuth).serve_forever, daemon=True).start()
    cfg = SupabaseConfig(f"http://127.0.0.1:{AUTH_PORT}", PUBLISHABLE, "sb_secret_unused")
    accounts = {"auth": SupabaseAuth(cfg), "repo": MemoryRepo(), "public": cfg.public()}
    acc = server(create_app(academic=False, accounts=accounts), ACCOUNTS_PORT)
    threading.Thread(target=acc.run, daemon=True).start()
    while not acc.started:  # the app on 8782 (which Playwright waits for) starts only once this one is up
        time.sleep(0.05)
    server(create_app(), APP_PORT).run()  # accounts off, academic demo on


if __name__ == "__main__":
    main()
