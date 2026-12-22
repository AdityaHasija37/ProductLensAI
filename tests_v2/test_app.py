"""Tests for the 2.0 web server. They start the real app on a free local port and make HTTP requests.
Needs the packages in requirements-v2.txt; skipped otherwise. Run: .venv/bin/python -m unittest tests_v2.test_app -v
"""

import json
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

try:
    import uvicorn
    from app_v2.main import create_app
except ImportError:  # pragma: no cover
    uvicorn = None


def oversized(port, path, size=600 * 1024):
    """POST that declares a too-large body without sending it: the server must answer 413 from the header alone.
    (Sending the bytes races the server closing the connection after its early 413.)"""
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.putrequest("POST", path)
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", str(size))
    conn.endheaders()
    resp = conn.getresponse()
    out = resp.status, {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return out


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@unittest.skipIf(uvicorn is None, "FastAPI and uvicorn are not installed (see requirements-v2.txt)")
class TestApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist = Path(tempfile.mkdtemp())
        (cls.dist / "assets").mkdir()
        (cls.dist / "index.html").write_text("<!doctype html><title>spa</title>")
        (cls.dist / "assets" / "app.js").write_text("console.log(1)")
        cls.port = free_port()
        cls.server = uvicorn.Server(uvicorn.Config(create_app(dist=cls.dist), host="127.0.0.1", port=cls.port,
                                                   log_level="error"))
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

    def req(self, path, method="GET", body=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
                                   headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def j(self, *a, **kw):
        status, headers, body = self.req(*a, **kw)
        return status, json.loads(body)

    def example(self):
        return self.j("/v2/api/examples/saved-cart-reminders")[1]

    def acks(self, brief):
        return {i["id"]: "Reviewed in test." for i in brief["issues"]}

    # ---- config and live lock

    def test_live_research_is_locked(self):
        status, cfg = self.j("/v2/api/config")
        self.assertEqual(status, 200)
        self.assertFalse(cfg["live"]["enabled"])
        status, body = self.j("/v2/api/research", method="POST", body={})
        self.assertEqual(status, 403)
        self.assertIn("switched off", body["detail"])

    def test_examples_are_labelled_synthetic(self):
        status, items = self.j("/v2/api/examples")
        self.assertEqual(status, 200)
        self.assertTrue(all(i["synthetic"] for i in items))
        brief = self.example()
        self.assertEqual(brief["meta"]["mode"], "fixture")
        self.assertIn("synthetic", brief["meta"]["note"].lower())

    def test_examples_are_identical_on_every_start(self):
        a = self.example()["sha256"]
        from app_v2.examples import build_examples
        self.assertEqual(build_examples()["saved-cart-reminders"]["sha256"], a)

    # ---- validation uses the engine's rules

    def test_validate_request(self):
        ok = self.j("/v2/api/research/validate", method="POST",
                    body={"product": "App", "feature": "A feature", "objective": "Decide", "audience": ""})[1]
        self.assertTrue(ok["valid"])
        self.assertNotIn("audience", ok["request"])
        bad = self.j("/v2/api/research/validate", method="POST",
                     body={"product": "App", "feature": "line\nbreak", "objective": "Decide"})[1]
        self.assertFalse(bad["valid"])
        self.assertIn("request.feature", bad["error"])
        extra = self.j("/v2/api/research/validate", method="POST",
                       body={"product": "App", "feature": "f", "objective": "o", "admin": True})[1]
        self.assertFalse(extra["valid"])

    def test_bad_json_and_oversized_bodies(self):
        self.assertEqual(self.req("/v2/api/research/validate", method="POST", raw=b"{nope")[0], 400)
        self.assertEqual(self.req("/v2/api/research/validate", method="POST", raw=b"[1]")[0], 400)
        self.assertEqual(oversized(self.port, "/v2/api/render/brief.md")[0], 413)

    # ---- finalize and render (audit R9, R3, S3)

    def test_finalize_requires_every_acknowledgement(self):
        brief = self.example()
        acks = self.acks(brief)
        partial = dict(list(acks.items())[1:])
        status, body = self.j("/v2/api/examples/saved-cart-reminders/finalize", method="POST",
                              body={"reviewer": "Tester", "review_seconds": 30, "acknowledgements": partial})
        self.assertEqual(status, 422)
        status, final = self.j("/v2/api/examples/saved-cart-reminders/finalize", method="POST",
                               body={"reviewer": "Tester", "review_seconds": 30, "acknowledgements": acks})
        self.assertEqual(status, 200)
        self.assertEqual(final["meta"]["status"], "finalized")
        self.assertEqual(final["review"]["reviewer"], "Tester")
        # nothing is stored: the example itself is still the review draft
        self.assertEqual(self.example()["meta"]["status"], "needs_review")

    def test_finalize_rejects_bad_input(self):
        acks = self.acks(self.example())
        for body in ({"reviewer": "", "review_seconds": 1, "acknowledgements": acks},
                     {"reviewer": "a\nb", "review_seconds": 1, "acknowledgements": acks},
                     {"reviewer": "T", "review_seconds": -1, "acknowledgements": acks},
                     {"reviewer": "T", "review_seconds": True, "acknowledgements": acks},
                     {"reviewer": "T", "review_seconds": 1, "acknowledgements": []}):
            self.assertEqual(self.req("/v2/api/examples/saved-cart-reminders/finalize", method="POST", body=body)[0],
                             422, body)

    def test_render_refuses_an_edited_brief(self):
        acks = self.acks(self.example())
        final = self.j("/v2/api/examples/saved-cart-reminders/finalize", method="POST",
                       body={"reviewer": "Tester", "review_seconds": 5, "acknowledgements": acks})[1]
        status, headers, md = self.req("/v2/api/render/brief.md", method="POST", body=final)
        self.assertEqual(status, 200)
        self.assertIn(b"Tester", md)
        final["sections"]["market"][1]["label"] = "verified"
        self.assertEqual(self.req("/v2/api/render/brief.html", method="POST", body=final)[0], 422)

    def test_exports_match_the_engine_renderer(self):
        from engine.render import to_html, to_markdown
        brief = self.example()
        s, h, md = self.req("/v2/api/examples/saved-cart-reminders/export/brief.md")
        self.assertEqual(md.decode(), to_markdown(brief))
        s, h, page = self.req("/v2/api/examples/saved-cart-reminders/export/brief.html")
        self.assertEqual(page.decode(), to_html(brief))
        self.assertIn("default-src 'none'", h["content-security-policy"])
        self.assertEqual(self.req("/v2/api/examples/saved-cart-reminders/export/../../etc/passwd")[0], 404)

    # ---- static app, headers, academic

    def test_spa_routes_and_security_headers(self):
        for path in ("/", "/new", "/research", "/examples/saved-cart-reminders", "/anything"):
            status, headers, body = self.req(path)
            self.assertEqual(status, 200, path)
            self.assertIn(b"<title>spa</title>", body)
            self.assertIn("script-src 'self'", headers["content-security-policy"])
            self.assertEqual(headers["x-frame-options"], "DENY")
        status, headers, _ = self.req("/assets/app.js")
        self.assertIn("immutable", headers["cache-control"])
        self.assertEqual(self.req("/assets/missing.js")[0], 404)
        self.assertEqual(self.req("/v2/api/nope")[0], 404)

    def test_path_traversal_is_refused(self):
        status, _, body = self.req("/%2e%2e/%2e%2e/requirements-v2.txt")
        self.assertNotIn(b"fastapi", body)

    def test_academic_demo_is_served_unchanged(self):
        status, headers, body = self.req("/academic/")
        self.assertEqual(status, 200)
        here = Path(__file__).resolve().parents[1]
        self.assertEqual(body, (here / "productlens_web" / "static" / "index.html").read_bytes())
        self.assertEqual(self.req("/app.js")[2], (here / "productlens_web" / "static" / "app.js").read_bytes())
        status, scen = self.j("/api/scenarios")
        self.assertEqual(status, 200)
        self.assertTrue(scen)


if __name__ == "__main__":
    unittest.main()
