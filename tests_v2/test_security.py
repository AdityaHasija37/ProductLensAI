"""Phase 5 security tests for the 2.0 web server: path traversal, cross-origin access, headers on every kind of
response, script injection through exports, and input that must never reach the database layer.
Run: .venv/bin/python -m unittest tests_v2.test_security -v
"""

import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

try:
    import uvicorn
    from app_v2.accounts import AccountError, MemoryRepo, SupabaseAuth, SupabaseConfig
    from app_v2.examples import build_examples
    from app_v2.main import create_app
    from engine.brief import seal
    from tests_v2.test_app import free_port, oversized
except ImportError:  # pragma: no cover
    uvicorn = None
    MemoryRepo = object  # lets the module import so the tests are skipped, not errored

UID = "33333333-3333-4333-8333-333333333333"


class SpyRepo(MemoryRepo):
    """Records every call, so tests can prove bad input never reached the database layer."""

    def __init__(self):
        super().__init__()
        self.calls = []

    def __getattribute__(self, name):
        attr = super().__getattribute__(name)
        if name in ("list_research", "get_research", "insert_research", "update_research", "delete_research",
                    "insert_share", "list_shares", "revoke_share", "get_shared"):
            def wrapped(*a):
                super(SpyRepo, self).__getattribute__("calls").append((name, a))
                return attr(*a)
            return wrapped
        return attr


def fake_supabase_http(method, url, headers, body=None, timeout=15):
    """Stands in for Supabase Auth: one valid token, everything else refused."""
    if headers.get("Authorization") == "Bearer good-token":
        return 200, {"id": UID, "email": "spy@example.com"}
    return 401, {"msg": "invalid JWT"}


@unittest.skipIf(uvicorn is None, "FastAPI and uvicorn are not installed (see requirements-v2.txt)")
class TestSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp())
        cls.dist = cls.root / "dist"
        (cls.dist / "assets").mkdir(parents=True)
        (cls.dist / "index.html").write_text("<!doctype html><title>spa</title>")
        (cls.dist / "assets" / "app.js").write_text("console.log(1)")
        (cls.root / "secret.txt").write_text("TOP-SECRET-OUTSIDE-DIST")
        cls.repo = SpyRepo()
        cfg = SupabaseConfig("https://abcdefghijklmnop.supabase.co", "sb_publishable_x", "sb_secret_x")
        accounts = {"auth": SupabaseAuth(cfg, http=fake_supabase_http), "repo": cls.repo, "public": cfg.public()}
        cls.port = free_port()
        cls.server = uvicorn.Server(uvicorn.Config(create_app(dist=cls.dist, academic=False, accounts=accounts),
                                                   host="127.0.0.1", port=cls.port, log_level="error"))
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        for _ in range(100):
            if cls.server.started:
                break
            time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(5)

    def req(self, path, method="GET", body=None, headers=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = {"Content-Type": "application/json", **(headers or {})}
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                status, hdrs, out = resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as e:
            status, hdrs = e.code, dict(e.headers)
            try:
                out = e.read()
            except ConnectionResetError:  # the server answers 413 and closes before the upload finishes
                out = b""
        return status, {k.lower(): v for k, v in hdrs.items()}, out

    # ---- files outside the built app are never served

    def test_path_traversal_variants(self):
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/%2e%2e%2fsecret.txt", "/assets/..%2f..%2fsecret.txt",
                     "/assets/%2e%2e/%2e%2e/secret.txt", "/%252e%252e/secret.txt", "/..%5csecret.txt",
                     "/assets/....//....//secret.txt"):
            status, _, body = self.req(path)
            self.assertNotIn(b"TOP-SECRET", body, path)

    # ---- the API is same-origin only

    def test_no_cross_origin_access(self):
        status, headers, _ = self.req("/v2/api/config", headers={"Origin": "https://evil.example"})
        self.assertNotIn("access-control-allow-origin", headers)
        status, headers, _ = self.req("/v2/api/me/research", method="OPTIONS",
                                      headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
        self.assertNotIn("access-control-allow-origin", headers)

    # ---- security headers on every kind of response

    def test_headers_on_every_response_type(self):
        responses = {
            "json": self.req("/v2/api/config"),
            "api 404": self.req("/v2/api/nothing-here"),
            "401": self.req("/v2/api/me"),
            "400": self.req("/v2/api/research/validate", method="POST", raw=b"not json"),
            "413": oversized(self.port, "/v2/api/research/validate") + (b"",),
            "html": self.req("/"),
            "asset": self.req("/assets/app.js"),
        }
        for name, (status, headers, body) in responses.items():
            self.assertEqual(headers.get("x-content-type-options"), "nosniff", name)
            self.assertEqual(headers.get("referrer-policy"), "no-referrer", name)
            self.assertEqual(headers.get("x-frame-options"), "DENY", name)
            self.assertNotIn(b"Traceback", body, name)
        csp = responses["html"][1]["content-security-policy"]
        self.assertIn("script-src 'self';", csp)
        self.assertNotIn("unsafe-inline", csp.split("style-src")[0])
        self.assertIn("frame-ancestors 'none'", csp)

    def test_chunked_upload_without_length_is_capped(self):
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.putrequest("POST", "/v2/api/research/validate")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Transfer-Encoding", "chunked")
        conn.endheaders()
        try:
            for _ in range(80):  # 80 x 8 KB = 640 KB, over the 512 KB limit
                chunk = b"x" * 8192
                conn.send(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
            conn.send(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass  # the server may stop reading once over the limit
        resp = conn.getresponse()
        self.assertEqual(resp.status, 413)
        conn.close()

    def test_no_api_docs_are_exposed(self):
        for path in ("/docs", "/redoc", "/openapi.json"):
            status, _, body = self.req(path)
            self.assertNotIn(b"swagger", body.lower(), path)
            self.assertNotIn(b'"openapi"', body, path)

    # ---- script injection through an export

    def test_html_export_escapes_injected_script(self):
        brief = build_examples()["saved-cart-reminders"]
        brief = json.loads(json.dumps(brief))
        brief["request"]["product"] = "<script>alert(1)</script>"
        brief["sections"]["market"][0]["text"] = "<img src=x onerror=alert(1)> [verified]"
        brief = seal(brief)  # a visitor can re-seal anything they post, so the renderer must escape
        status, headers, html = self.req("/v2/api/render/brief.html", method="POST", body=brief)
        self.assertEqual(status, 200)
        self.assertNotIn(b"<script>alert", html)
        self.assertNotIn(b"<img src=x", html)
        self.assertIn(b"&lt;script&gt;", html)
        self.assertIn("attachment", headers["content-disposition"])
        self.assertIn("default-src 'none'", headers["content-security-policy"])

    # ---- sign-in and input that must not reach the database

    def test_bad_tokens_are_refused_without_touching_the_database(self):
        self.repo.calls.clear()
        for value in ("Bearer wrong", "Bearer " + "x" * 10000, "Basic abc", "", "Bearer "):
            status, _, body = self.req("/v2/api/me/research", headers={"Authorization": value} if value else {})
            self.assertEqual(status, 401, value[:20])
        self.assertEqual(self.repo.calls, [])

    def test_malformed_ids_and_tokens_never_reach_the_database(self):
        good = {"Authorization": "Bearer good-token"}
        self.repo.calls.clear()
        for path in ("/v2/api/me/research/not-a-uuid", f"/v2/api/me/research/{UID}%26user_id=neq.x",
                     "/v2/api/me/research/ABCDEF12-3333-4333-8333-333333333333", "/v2/api/me/research/..%2f..%2fshares"):
            self.assertEqual(self.req(path, headers=good)[0], 404, path)
        for token in ("short", "a" * 23, "a" * 65, "bad*token" + "a" * 20, "aaaaaaaaaaaaaaaaaaaaaaaa%26revoked_at=not.is.null"):
            self.assertEqual(self.req(f"/v2/api/shared/{token}")[0], 404, token)
            self.assertEqual(self.req(f"/v2/api/me/shares/{token}", method="DELETE", headers=good)[0], 404, token)
        self.assertEqual(self.repo.calls, [])

    def test_saved_drafts_reject_unexpected_fields_and_control_characters(self):
        good = {"Authorization": "Bearer good-token"}
        base = {"product": "App", "feature": "A feature", "objective": "Decide"}
        for req in (dict(base, extra="x"), dict(base, product="A\u0000pp"), dict(base, feature="x" * 5000),
                    dict(base, product=["list"])):
            status, _, _ = self.req("/v2/api/me/research", method="POST", body={"kind": "draft", "request": req},
                                    headers=good)
            self.assertEqual(status, 422, str(req)[:60])

    def test_sign_in_service_outage_is_503_not_500(self):
        cfg = SupabaseConfig("https://abcdefghijklmnop.supabase.co", "p", "s")
        auth = SupabaseAuth(cfg, http=lambda *a, **k: (599, None))
        with self.assertRaises(AccountError) as e:
            auth.user("anything")
        self.assertEqual(e.exception.status, 503)


if __name__ == "__main__":
    unittest.main()
