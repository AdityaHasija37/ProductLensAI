"""Offline tests for the live Claude provider. Nothing here can spend money:
a fake client replays the synthetic fixture in the shape of Claude API responses, and the SDK is never imported.
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from engine import prompts
from engine.claude_provider import (MODELS, ClaudeProvider, PaidCallsLocked, make_real_client, price)
from engine.providers import FixtureProvider, ProviderError
from engine.robots import RobotsChecker
from engine.run import Engine
from engine.schema import PLAN, SYNTHESIS, SchemaError, to_json_schema
from engine.store import FileStore
from tests_v2.test_engine import clock

FIXTURE = FixtureProvider().data
PROMPT_NAME = {prompts.load(n)[0]: n for n in prompts.NAMES}


def usage(i=1000, o=200, searches=0):
    return {"input_tokens": i, "output_tokens": o, "server_tool_use": {"web_search_requests": searches}}


def resp(content, stop="end_turn", model="claude-haiku-5-5", u=None):
    return {"content": content, "stop_reason": stop, "model": model, "usage": u or usage()}


class FakeMessages:
    def __init__(self, owner):
        self.owner = owner

    def create(self, **kw):
        self.owner.requests.append(kw)
        return self.owner.respond(kw)


class FakeClient:
    """Answers like the Claude API would, from the synthetic fixture. Records every request."""

    def __init__(self, data=FIXTURE, overrides=None):
        self.data, self.overrides, self.requests = data, overrides or {}, []
        self.messages = FakeMessages(self)
        self.beta = type("B", (), {"messages": FakeMessages(self)})()

    def respond(self, kw):
        tools = kw.get("tools") or []
        text = kw["messages"][0]["content"]
        if tools and tools[0]["type"].startswith("web_search"):
            query = text.split("for: ", 1)[1]
            items = [{"type": "web_search_result", "url": r["url"], "title": r["title"],
                      "encrypted_content": "x", "page_age": None} for r in self.data["search"].get(query, [])]
            return resp([{"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {"query": query}},
                         {"type": "web_search_tool_result", "tool_use_id": "s1", "content": items},
                         {"type": "text", "text": "done"}], u=usage(3000, 20, 1))
        if tools and tools[0]["type"].startswith("web_fetch"):
            url = text.split("page: ", 1)[1]
            page = self.data["pages"].get(url)
            res = ({"type": "web_fetch_tool_result_error", "error_code": "url_not_accessible"} if page is None else
                   {"type": "web_fetch_result", "url": url, "retrieved_at": "2026-12-20T12:00:00Z",
                    "content": {"type": "document", "title": page["title"],
                                "source": {"type": "text", "media_type": "text/plain", "data": page["text"]}}})
            return resp([{"type": "web_fetch_tool_result", "tool_use_id": "f1", "content": res},
                         {"type": "text", "text": "done"}], u=usage(2000, 10))
        name = PROMPT_NAME[kw["system"]]
        if name in self.overrides:
            return self.overrides[name](kw)
        payload = json.loads(text)
        out = {"plan": lambda: self.data["plan"], "synthesize": lambda: self.data["synthesis"],
               "check": lambda: self.data["check"], "experiments": lambda: self.data["experiments"],
               "extract": lambda: self.data["extract"].get(payload["page"]["url"], {"items": []})}[name]()
        return resp([{"type": "text", "text": json.dumps(out)}], model=kw["model"])


def robots_from(disallowed):
    def fetch(origin):
        rules = [f"Disallow: {u.split(origin, 1)[1]}" for u in disallowed if u.startswith(origin)]
        return 200, "User-agent: *\n" + "\n".join(rules)
    return RobotsChecker(fetch)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def provider(self, **kw):
        client = FakeClient(**kw)
        return ClaudeProvider(client, robots=robots_from(FIXTURE["robots_disallow"])), client


class TestSpendLock(unittest.TestCase):
    def test_locked_without_every_condition(self):
        key = {"ANTHROPIC_API_KEY": "test-placeholder"}
        for allow, env in ((False, {}), (False, dict(key, PRODUCTLENS_ALLOW_PAID_CALLS="yes-i-accept-charges")),
                           (True, key), (True, dict(key, PRODUCTLENS_ALLOW_PAID_CALLS="yes")),
                           (True, {"PRODUCTLENS_ALLOW_PAID_CALLS": "yes-i-accept-charges"})):
            with self.assertRaises(PaidCallsLocked):
                make_real_client(allow_paid=allow, env=env)
        self.assertNotIn("anthropic", sys.modules)

    def test_provider_needs_an_explicit_client(self):
        with self.assertRaises(PaidCallsLocked):
            ClaudeProvider(None)


class TestRequests(Base):
    def test_full_live_path_offline_matches_fixture_labels(self):
        prov, client = self.provider()
        eng = Engine(FileStore(self.tmp / "s"), prov, clock=clock)
        eng.create(FIXTURE["request"], mode="live", run_id="r1")
        eng.plan("r1")
        eng.approve_plan("r1", approved_by="test")
        brief = eng.research("r1")
        labels = {f["id"]: f["label"] for s in brief["sections"].values() for f in s}
        self.assertEqual(sum(v == "verified" for v in labels.values()), 3)
        self.assertEqual(labels["M2"], "hypothesis")
        self.assertEqual(brief["meta"]["provider"], "claude")
        self.assertGreater(brief["usage"]["cost_usd"], 0)
        fetched = [r["messages"][0]["content"] for r in client.requests
                   if (r.get("tools") or [{}])[0].get("type", "").startswith("web_fetch")]
        self.assertFalse(any("baymard" in f or "blocked-robots" in f for f in fetched))

    def test_tool_and_model_settings(self):
        prov, client = self.provider()
        prov.search("grocery cart abandonment rate")
        prov.fetch("https://research.fixture.example/grocery-carts")
        prov.plan(FIXTURE["request"], prompts.load("plan")[0])
        s, f, p = client.requests
        self.assertEqual(s["tools"][0]["type"], "web_search_20250305")
        self.assertEqual(s["tools"][0]["max_uses"], 1)
        self.assertIn("baymard.com", s["tools"][0]["blocked_domains"])
        self.assertEqual(f["tools"][0]["type"], "web_fetch_20250910")
        self.assertEqual(f["tools"][0]["allowed_domains"], ["research.fixture.example"])
        self.assertEqual((s["model"], f["model"], p["model"]), (MODELS["searcher"], MODELS["searcher"], MODELS["planner"]))
        self.assertEqual(p["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(p["fallbacks"], "default")
        self.assertNotIn("temperature", p)

    def test_json_schemas_are_strict_and_have_no_unsupported_limits(self):
        def walk(node):
            if isinstance(node, dict):
                if node.get("type") == "object":
                    self.assertIs(node["additionalProperties"], False)
                    self.assertEqual(set(node["required"]), set(node["properties"]))
                for bad in ("minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems"):
                    self.assertNotIn(bad, node)
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        for spec in (PLAN, SYNTHESIS):
            walk(to_json_schema(spec))


class TestResponses(Base):
    def test_search_error_and_empty(self):
        prov, client = self.provider()
        self.assertEqual(prov.search("no such query")[0], [])
        client.respond = lambda kw: resp([{"type": "web_search_tool_result", "tool_use_id": "s",
                                           "content": {"type": "web_search_tool_result_error",
                                                       "error_code": "too_many_requests"}}])
        with self.assertRaises(ProviderError):
            prov.search("x")

    def test_fetch_errors_and_pdf(self):
        prov, client = self.provider()
        with self.assertRaises(ProviderError):
            prov.fetch("https://missing.fixture.example/x")
        client.respond = lambda kw: resp([{"type": "web_fetch_tool_result", "tool_use_id": "f", "content": {
            "type": "web_fetch_result", "url": "u", "content": {"type": "document", "title": "t",
                                                                 "source": {"type": "base64", "data": "JVBE"}}}}])
        with self.assertRaises(ProviderError):
            prov.fetch("https://x.fixture.example/a.pdf")

    def test_refusal_truncation_and_bad_json_fail(self):
        for stop, text, exc in (("refusal", "{}", ProviderError), ("max_tokens", "{", ProviderError),
                                ("end_turn", "not json", SchemaError)):
            prov, _ = self.provider(overrides={"plan": lambda kw, s=stop, t=text: resp(
                [{"type": "text", "text": t}], stop=s, model=kw["model"])})
            with self.assertRaises(exc, msg=stop):
                prov.plan(FIXTURE["request"], prompts.load("plan")[0])

    def test_pause_turn_is_resumed_and_both_parts_are_priced(self):
        calls = []

        def plan(kw):
            calls.append(len(kw["messages"]))
            if len(calls) == 1:
                return resp([], stop="pause_turn", model=kw["model"])
            return resp([{"type": "text", "text": json.dumps(FIXTURE["plan"])}], model=kw["model"])
        prov, _ = self.provider(overrides={"plan": plan})
        data, cost = prov.plan(FIXTURE["request"], prompts.load("plan")[0])
        self.assertEqual(calls, [1, 2])
        self.assertAlmostEqual(cost, 2 * price("claude-sonnet-5-5", usage()))
        self.assertEqual(data, FIXTURE["plan"])


class TestPricing(unittest.TestCase):
    def test_prices(self):
        self.assertAlmostEqual(price("claude-haiku-5-5", usage(50_000, 0)), 0.005)
        self.assertAlmostEqual(price("claude-sonnet-5-5", usage(0, 1_000_000)), 10.00)
        self.assertAlmostEqual(price("claude-haiku-5-5", usage(0, 0, searches=3)), 0.03)
        self.assertAlmostEqual(price("claude-haiku-5-5", usage(200_000, 0)), 0.10)   # long-prompt rate
        self.assertAlmostEqual(price("some-new-model", usage(1_000_000, 0)), 10.00)   # priced high when unknown


class TestRobots(unittest.TestCase):
    def test_rules(self):
        self.assertTrue(RobotsChecker(lambda o: (404, ""))("https://a.example/x"))
        self.assertFalse(RobotsChecker(lambda o: (403, ""))("https://a.example/x"))
        self.assertFalse(RobotsChecker(lambda o: (_ for _ in ()).throw(OSError("timeout")))("https://a.example/x"))
        rc = RobotsChecker(lambda o: (200, "User-agent: Claude-User\nDisallow: /private\n"))
        self.assertFalse(rc("https://a.example/private/1"))
        self.assertTrue(rc("https://a.example/public"))

    def test_robots_is_fetched_once_per_host(self):
        seen = []
        rc = RobotsChecker(lambda o: (seen.append(o), (404, ""))[1])
        rc("https://a.example/1")
        rc("https://a.example/2")
        self.assertEqual(seen, ["https://a.example"])


if __name__ == "__main__":
    unittest.main()
