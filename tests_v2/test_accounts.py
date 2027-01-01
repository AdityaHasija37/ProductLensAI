"""Tests for accounts (Phase 4): saved research, share links and the Supabase adapters.

No real Supabase project is contacted. The API tests run the real app with an in-memory store and a fake
sign-in check; the adapter tests check the exact requests sent, using a fake HTTP function.
Run: .venv/bin/python -m unittest tests_v2.test_accounts -v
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
    from app_v2.accounts import (AccountError, MemoryRepo, SupabaseAuth, SupabaseConfig, SupabaseRepo, WriteLimiter,
                                 is_finalized_example)
    from app_v2.examples import build_examples
    from app_v2.main import create_app
    from engine.finalize import finalize_brief
    from tests_v2.test_app import free_port
except ImportError:  # pragma: no cover
    uvicorn = None

ALICE = {"id": "11111111-1111-4111-8111-111111111111", "email": "alice@example.com"}
BOB = {"id": "22222222-2222-4222-8222-222222222222", "email": "bob@example.com"}
URL = "https://abcdefghijklmnop.supabase.co"


class FakeAuth:
    tokens = {"tok-alice": ALICE, "tok-bob": BOB, "tok-carol": {"id": "44444444-4444-4444-8444-444444444444",
                                                                "email": "carol@example.com"}}
    deleted = []

    def user(self, token):
        if token not in self.tokens or self.tokens[token]["id"] in self.deleted:
            raise AccountError(401, "sign in again")
        return dict(self.tokens[token])

    def delete_user(self, uid):
        self.deleted.append(uid)


def finalized_example(reviewer="Tester"):
    ex = build_examples()["saved-cart-reminders"]
    return finalize_brief(ex, reviewer=reviewer, review_seconds=40,
                          acknowledgements={i["id"]: "Reviewed in test." for i in ex["issues"]},
                          now="2026-12-21T00:00:00+00:00")


DRAFT = {"product": "Grocery app", "feature": "Saved-cart reminders for shoppers",
         "objective": "Decide whether to test reminders", "audience": "", "constraints": ""}


@unittest.skipIf(uvicorn is None, "FastAPI and uvicorn are not installed (see requirements-v2.txt)")
class TestAccountsApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist = Path(tempfile.mkdtemp())
        (cls.dist / "index.html").write_text("<!doctype html><title>spa</title>")
        cls.repo = MemoryRepo()
        accounts = {"auth": FakeAuth(), "repo": cls.repo, "public": {"url": URL, "publishable_key": "sb_publishable_x"}}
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

    def setUp(self):
        self.repo.research.clear()
        self.repo.shares.clear()

    def call(self, path, method="GET", body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                status, raw, headers = resp.status, resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as e:
            status, raw, headers = e.code, e.read(), dict(e.headers)
        headers = {k.lower(): v for k, v in headers.items()}
        try:
            return status, json.loads(raw or b"null"), headers
        except ValueError:
            return status, raw, headers

    def save_brief(self, token="tok-alice", brief=None):
        return self.call("/v2/api/me/research", "POST", {"kind": "brief", "brief": brief or finalized_example()}, token)

    # ---- config and sign-in

    def test_config_exposes_only_public_values(self):
        status, cfg, headers = self.call("/v2/api/config")
        self.assertEqual(cfg["accounts"], {"enabled": True, "url": URL, "publishable_key": "sb_publishable_x"})
        self.assertNotIn("secret", json.dumps(cfg))

    def test_spa_csp_allows_the_supabase_url(self):
        status, _, headers = self.call("/")
        self.assertIn(f"connect-src 'self' {URL};", headers["content-security-policy"])

    def test_share_and_sign_in_pages_are_not_indexed_or_cached(self):
        for path in ("/s/" + "a" * 32, "/auth/confirm", "/research/" + ALICE["id"]):
            status, _, headers = self.call(path)
            self.assertEqual(status, 200, path)  # the single-page app handles the route
            self.assertEqual(headers["x-robots-tag"], "noindex, nofollow")
            self.assertEqual(headers["cache-control"], "no-store")
            self.assertEqual(headers["referrer-policy"], "no-referrer")  # tokens never leak to linked sites

    def test_requests_without_a_valid_token_are_refused(self):
        for token in (None, "nope"):
            self.assertEqual(self.call("/v2/api/me", token=token)[0], 401)
            self.assertEqual(self.call("/v2/api/me/research", token=token)[0], 401)
        self.assertEqual(self.call("/v2/api/me", token="tok-alice")[1], ALICE)

    # ---- drafts

    def test_drafts_are_validated_saved_and_edited(self):
        status, item, _ = self.call("/v2/api/me/research", "POST", {"kind": "draft", "request": DRAFT}, "tok-alice")
        self.assertEqual(status, 200)
        self.assertEqual((item["kind"], item["status"], item["title"]), ("draft", "draft", "Grocery app"))
        self.assertNotIn("audience", item["request"])  # empty optional fields are dropped
        bad = dict(DRAFT, product="")
        self.assertEqual(self.call("/v2/api/me/research", "POST", {"kind": "draft", "request": bad}, "tok-alice")[0], 422)
        status, edited, _ = self.call(f"/v2/api/me/research/{item['id']}", "PUT",
                                      {"kind": "draft", "request": dict(DRAFT, product="Grocery app v2")}, "tok-alice")
        self.assertEqual((status, edited["title"]), (200, "Grocery app v2"))

    def test_unknown_kind_and_bad_ids_are_refused(self):
        self.assertEqual(self.call("/v2/api/me/research", "POST", {"kind": "page", "html": "<b>x</b>"}, "tok-alice")[0], 422)
        self.assertEqual(self.call("/v2/api/me/research/not-a-uuid", token="tok-alice")[0], 404)
        self.assertEqual(self.call("/v2/api/me/shares/bad*token", "DELETE", token="tok-alice")[0], 404)

    # ---- briefs: only finalized example copies

    def test_only_an_unchanged_finalized_example_can_be_saved(self):
        status, item, _ = self.save_brief()
        self.assertEqual((status, item["kind"], item["example_id"]), (200, "brief", "saved-cart-reminders"))
        # the review draft (not finalized) is refused
        draft = build_examples()["saved-cart-reminders"]
        self.assertEqual(self.save_brief(brief=draft)[0], 422)
        # an edited brief is refused, even if it is re-sealed so its hash matches
        from engine.brief import seal
        edited = finalized_example()
        edited["summary"]["recommendation"] = "Buy crypto now at example.org"
        self.assertEqual(self.save_brief(brief=edited)[0], 422)
        self.assertEqual(self.save_brief(brief=seal(edited))[0], 422)

    def test_saving_the_same_example_again_replaces_the_copy(self):
        first = self.save_brief()[1]
        second = self.save_brief(brief=finalized_example(reviewer="Second look"))[1]
        self.assertEqual(first["id"], second["id"])
        items = self.call("/v2/api/me/research", token="tok-alice")[1]
        self.assertEqual(len(items), 1)
        self.assertEqual(self.call(f"/v2/api/me/research/{first['id']}", token="tok-alice")[1]["brief"]["review"]["reviewer"],
                         "Second look")

    # ---- isolation between accounts

    def test_one_account_cannot_see_or_change_anothers_items(self):
        item = self.save_brief("tok-alice")[1]
        rid = item["id"]
        self.assertEqual(self.call("/v2/api/me/research", token="tok-bob")[1], [])
        self.assertEqual(self.call(f"/v2/api/me/research/{rid}", token="tok-bob")[0], 404)
        self.assertEqual(self.call(f"/v2/api/me/research/{rid}", "DELETE", token="tok-bob")[0], 404)
        self.assertEqual(self.call(f"/v2/api/me/research/{rid}/shares", "POST", token="tok-bob")[0], 404)
        share = self.call(f"/v2/api/me/research/{rid}/shares", "POST", token="tok-alice")[1]
        self.assertEqual(self.call(f"/v2/api/me/shares/{share['token']}", "DELETE", token="tok-bob")[0], 404)
        self.assertEqual(self.call(f"/v2/api/me/research/{rid}", token="tok-alice")[0], 200)

    # ---- share links

    def test_share_link_lifecycle(self):
        rid = self.save_brief()[1]["id"]
        status, share, _ = self.call(f"/v2/api/me/research/{rid}/shares", "POST", token="tok-alice")
        self.assertEqual(status, 200)
        self.assertEqual(share["path"], f"/s/{share['token']}")
        self.assertGreaterEqual(len(share["token"]), 24)
        listed = self.call("/v2/api/me/research", token="tok-alice")[1]
        self.assertTrue(listed[0]["shared"])
        # the public page needs no sign-in and never reveals the owner
        status, shared, headers = self.call(f"/v2/api/shared/{share['token']}")
        self.assertEqual(status, 200)
        self.assertEqual(set(shared), {"shared_at", "brief"})
        self.assertNotIn("alice", json.dumps(shared))
        self.assertEqual(headers["cache-control"], "no-store")
        # revoke: the link stops working at once
        self.assertEqual(self.call(f"/v2/api/me/shares/{share['token']}", "DELETE", token="tok-alice")[0], 200)
        self.assertEqual(self.call(f"/v2/api/shared/{share['token']}")[0], 404)
        self.assertEqual(self.call(f"/v2/api/me/shares/{share['token']}", "DELETE", token="tok-alice")[0], 404)

    def test_drafts_cannot_be_shared_and_deleting_removes_links(self):
        draft = self.call("/v2/api/me/research", "POST", {"kind": "draft", "request": DRAFT}, "tok-alice")[1]
        self.assertEqual(self.call(f"/v2/api/me/research/{draft['id']}/shares", "POST", token="tok-alice")[0], 422)
        rid = self.save_brief()[1]["id"]
        token = self.call(f"/v2/api/me/research/{rid}/shares", "POST", token="tok-alice")[1]["token"]
        self.assertEqual(self.call(f"/v2/api/me/research/{rid}", "DELETE", token="tok-alice")[0], 200)
        self.assertEqual(self.call(f"/v2/api/shared/{token}")[0], 404)

    def test_unknown_share_token_is_404(self):
        self.assertEqual(self.call("/v2/api/shared/" + "a" * 32)[0], 404)
        self.assertEqual(self.call("/v2/api/shared/short")[0], 404)

    # ---- deleting an account

    def test_delete_account_removes_everything_and_needs_confirmation(self):
        carol = "tok-carol"
        rid = self.save_brief(carol)[1]["id"]
        token = self.call(f"/v2/api/me/research/{rid}/shares", "POST", token=carol)[1]["token"]
        self.call("/v2/api/me/research", "POST", {"kind": "draft", "request": DRAFT}, carol)
        alice_item = self.save_brief("tok-alice")[1]
        self.assertEqual(self.call("/v2/api/me", "DELETE", {}, carol)[0], 422)          # no confirmation
        self.assertEqual(self.call("/v2/api/me", "DELETE", {"confirm": "yes"}, carol)[0], 422)
        self.assertEqual(self.call("/v2/api/me", "DELETE", {"confirm": True}, carol)[0], 200)
        self.assertIn(FakeAuth.tokens[carol]["id"], FakeAuth.deleted)
        self.assertEqual(self.call(f"/v2/api/shared/{token}")[0], 404)
        self.assertFalse([r for r in self.repo.research.values() if r["user_id"] == FakeAuth.tokens[carol]["id"]])
        self.assertEqual(self.call("/v2/api/me", token=carol)[0], 401)
        # other accounts are untouched
        self.assertEqual(self.call(f"/v2/api/me/research/{alice_item['id']}", token="tok-alice")[0], 200)
        self.assertEqual(self.call("/v2/api/me", "DELETE", {"confirm": True})[0], 401)  # not signed in

    # ---- quotas

    def test_item_quota(self):
        from app_v2.accounts import MAX_ITEMS_PER_USER
        for _ in range(MAX_ITEMS_PER_USER):
            self.repo.insert_research(ALICE["id"], {"kind": "draft", "title": "x", "status": "draft", "request": DRAFT})
        status, body, _ = self.call("/v2/api/me/research", "POST", {"kind": "draft", "request": DRAFT}, "tok-alice")
        self.assertEqual(status, 409)
        self.assertEqual(self.call("/v2/api/me/research", "POST", {"kind": "draft", "request": DRAFT}, "tok-bob")[0], 200)


@unittest.skipIf(uvicorn is None, "FastAPI and uvicorn are not installed (see requirements-v2.txt)")
class TestAccountsOff(unittest.TestCase):
    def test_accounts_off_by_default(self):
        app = create_app(dist=Path(tempfile.mkdtemp()), academic=False)
        port = free_port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/v2/api/config", timeout=10) as r:
                self.assertEqual(json.loads(r.read())["accounts"], {"enabled": False})
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/v2/api/me", timeout=10)
            self.assertEqual(e.exception.code, 503)
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/v2/api/shared/" + "a" * 32, timeout=10)
            self.assertEqual(e.exception.code, 404)
        finally:
            server.should_exit = True
            t.join(5)


class FakeHttp:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def __call__(self, method, url, headers, body=None, timeout=15):
        self.calls.append((method, url, headers, body))
        return self.responses.pop(0)


@unittest.skipIf(uvicorn is None, "app_v2 needs the packages in requirements-v2.txt")
class TestSupabaseAdapters(unittest.TestCase):
    cfg = None

    def setUp(self):
        self.cfg = SupabaseConfig(URL, "sb_publishable_pub", "sb_secret_sec")

    def test_config_from_env(self):
        env = {"SUPABASE_URL": URL + "/", "SUPABASE_PUBLISHABLE_KEY": "p", "SUPABASE_SECRET_KEY": "s"}
        self.assertEqual(SupabaseConfig.from_env(env).url, URL)
        self.assertIsNone(SupabaseConfig.from_env({"SUPABASE_URL": URL}))
        with self.assertRaises(ValueError):
            SupabaseConfig.from_env(dict(env, SUPABASE_URL="http://evil.example.com"))
        self.assertNotIn("s", SupabaseConfig.from_env(env).public().values())

    def test_auth_checks_the_token_with_supabase_and_caches_it(self):
        clock = [0.0]
        http = FakeHttp([(200, {"id": ALICE["id"], "email": ALICE["email"], "role": "authenticated"})] * 2)
        auth = SupabaseAuth(self.cfg, http=http, clock=lambda: clock[0])
        self.assertEqual(auth.user("jwt-1"), ALICE)
        method, url, headers, _ = http.calls[0]
        self.assertEqual((method, url), ("GET", f"{URL}/auth/v1/user"))
        self.assertEqual(headers["apikey"], "sb_publishable_pub")
        self.assertEqual(headers["Authorization"], "Bearer jwt-1")
        auth.user("jwt-1")
        self.assertEqual(len(http.calls), 1)  # cached
        clock[0] = 61
        auth.user("jwt-1")
        self.assertEqual(len(http.calls), 2)  # cache expired

    def test_config_refuses_swapped_keys(self):
        base = {"SUPABASE_URL": URL}
        for pub, sec in (("sb_secret_a", "sb_secret_b"), ("sb_publishable_a", "sb_publishable_b"), ("same", "same")):
            with self.assertRaises(ValueError):
                SupabaseConfig.from_env(dict(base, SUPABASE_PUBLISHABLE_KEY=pub, SUPABASE_SECRET_KEY=sec))

    def test_delete_user_uses_the_admin_api_with_the_secret_key(self):
        http = FakeHttp([(200, {})])
        SupabaseAuth(self.cfg, http=http).delete_user(ALICE["id"])
        method, url, headers, _ = http.calls[0]
        self.assertEqual((method, url), ("DELETE", f"{URL}/auth/v1/admin/users/{ALICE['id']}"))
        self.assertEqual(headers, {"apikey": "sb_secret_sec"})
        with self.assertRaises(AccountError):
            SupabaseAuth(self.cfg, http=FakeHttp([])).delete_user("not-a-uuid")
        with self.assertRaises(AccountError) as e:
            SupabaseAuth(self.cfg, http=FakeHttp([(500, None)])).delete_user(ALICE["id"])
        self.assertEqual(e.exception.status, 502)

    def test_repo_delete_all_is_scoped_to_the_user(self):
        http = FakeHttp([(200, None), (200, None)])
        SupabaseRepo(self.cfg, http=http).delete_all(ALICE["id"])
        self.assertEqual([c[0] for c in http.calls], ["DELETE", "DELETE"])
        for c in http.calls:
            self.assertIn(f"user_id=eq.{ALICE['id']}", c[1])

    def test_access_log_drops_query_strings(self):
        import logging
        from app_v2.__main__ import DropQueryStrings
        r = logging.LogRecord("uvicorn.access", 20, "", 0, '%s - "%s %s HTTP/%s" %d',
                              ("1.2.3.4:5", "GET", "/auth/confirm?code=one-time-secret", "1.1", 200), None)
        DropQueryStrings().filter(r)
        self.assertNotIn("one-time-secret", r.getMessage())
        self.assertIn("/auth/confirm", r.getMessage())

    def test_auth_refuses_bad_tokens(self):
        for resp in ((401, {"msg": "bad jwt"}), (200, {"id": "not-a-uuid"}), (200, None)):
            auth = SupabaseAuth(self.cfg, http=FakeHttp([resp]))
            with self.assertRaises(AccountError) as e:
                auth.user("jwt")
            self.assertEqual(e.exception.status, 401)
        with self.assertRaises(AccountError):
            SupabaseAuth(self.cfg, http=FakeHttp([])).user("")

    def test_repo_sends_the_secret_key_and_filters_by_user(self):
        http = FakeHttp([(200, []), (201, [{"id": "r1"}]), (200, [])])
        repo = SupabaseRepo(self.cfg, http=http)
        repo.list_research(ALICE["id"])
        repo.insert_research(ALICE["id"], {"kind": "draft"})
        repo.get_research(ALICE["id"], "r1")
        (m1, u1, h1, _), (m2, u2, h2, b2), (m3, u3, _, _) = http.calls
        self.assertEqual(h1["apikey"], "sb_secret_sec")
        self.assertNotIn("Authorization", h1)  # new-style secret keys are not JWTs
        self.assertIn(f"user_id=eq.{ALICE['id']}", u1)
        self.assertTrue(u1.startswith(f"{URL}/rest/v1/research?"))
        self.assertEqual((m2, b2["user_id"], h2["Prefer"]), ("POST", ALICE["id"], "return=representation"))
        self.assertIn(f"user_id=eq.{ALICE['id']}", u3)
        self.assertIn("id=eq.r1", u3)

    def test_repo_legacy_service_role_key_also_sends_bearer(self):
        http = FakeHttp([(200, [])])
        SupabaseRepo(SupabaseConfig(URL, "anon", "eyJhbGciOi.legacy"), http=http).list_research(ALICE["id"])
        self.assertEqual(http.calls[0][2]["Authorization"], "Bearer eyJhbGciOi.legacy")

    def test_repo_errors_become_502_without_details(self):
        repo = SupabaseRepo(self.cfg, http=FakeHttp([(500, {"message": "internal secret detail"})]))
        with self.assertRaises(AccountError) as e:
            repo.list_research(ALICE["id"])
        self.assertEqual(e.exception.status, 502)
        self.assertNotIn("secret", e.exception.message)

    def test_shared_lookup_only_returns_active_links(self):
        http = FakeHttp([(200, [{"created_at": "t", "research": {"kind": "brief", "status": "finalized", "brief": {}}}]),
                         (200, [])])
        repo = SupabaseRepo(self.cfg, http=http)
        self.assertEqual(repo.get_shared("tok")["shared_at"], "t")
        self.assertIsNone(repo.get_shared("tok"))
        self.assertIn("revoked_at=is.null", http.calls[0][1])
        self.assertNotIn("user_id", http.calls[0][1].split("select=")[1].split("&")[0])

    def test_write_limiter(self):
        clock = [0.0]
        lim = WriteLimiter(per_hour=2, clock=lambda: clock[0])
        lim.check("u")
        lim.check("u")
        with self.assertRaises(AccountError) as e:
            lim.check("u")
        self.assertEqual(e.exception.status, 429)
        lim.check("other")
        clock[0] = 3601
        lim.check("u")

    def test_is_finalized_example(self):
        examples = build_examples()
        self.assertEqual(is_finalized_example(finalized_example(), examples), "saved-cart-reminders")
        self.assertIsNone(is_finalized_example(examples["saved-cart-reminders"], examples))
        self.assertIsNone(is_finalized_example({"meta": {}}, examples))
        self.assertIsNone(is_finalized_example(None, examples))


if __name__ == "__main__":
    unittest.main()
