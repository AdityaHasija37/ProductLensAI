"""Live research through the Claude API. LOCKED BY DEFAULT: Aditya asked that no real money be spent.

The provider makes paid calls only when it is given a real client, and it builds one only if every one of these
holds: `allow_paid=True` is passed in code, the environment variable PRODUCTLENS_ALLOW_PAID_CALLS is exactly
"yes-i-accept-charges", and ANTHROPIC_API_KEY is set server-side. Tests pass a fake client and never import the
SDK. The key never leaves the server and is never written to a run, a brief or a log.

Calls (all through one `_create`, which retries pause_turn, refuses refusals and truncation, and prices usage):
- search:  Haiku 5.5 with web_search_20250305, max_uses 1, Baymard blocked. Only the result blocks are used.
- fetch:   Haiku 5.5 with web_fetch_20250910, max_uses 1, allowed_domains limited to the URL's host.
- plan / synthesize / experiments: Sonnet 5.5 with a strict JSON-schema output (server-side fallback on).
- extract / check: Haiku 5.5 with a strict JSON-schema output, effort low.
The basic (non-dynamic-filtering) web tool versions are used on purpose: their raw result blocks are returned
directly, which the code checks need, and they run no code-execution step.
"""

import json
import os
from urllib.parse import urlsplit

from .policy import BLOCKED_DOMAINS, host_of
from .providers import Provider, ProviderError
from .robots import RobotsChecker
from .schema import EXPERIMENTS, EXTRACTION, PLAN, SEMANTIC_CHECK, SYNTHESIS, SchemaError, to_json_schema

UNLOCK_VALUE = "yes-i-accept-charges"
MODELS = {"planner": "claude-sonnet-5-5", "writer": "claude-sonnet-5-5",
          "extractor": "claude-haiku-5-5", "checker": "claude-haiku-5-5", "searcher": "claude-haiku-5-5"}
# USD per million tokens (input, output), checked 2026-12-20. Unknown models are priced at the highest rate.
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), "claude-sonnet-5": (2.00, 10.00),
          "claude-opus-5-5": (4.00, 20.00)}
UNKNOWN_PRICE = (10.00, 50.00)
HAIKU_LONG_PROMPT = 100_000          # Haiku 5.5 is $0.50 / $2.50 above this many prompt tokens
SEARCH_USD = 0.01                    # $10 per 1,000 searches
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_PAUSE_RESUMES = 2
PAGE_TOKENS = 12_000


class PaidCallsLocked(RuntimeError):
    pass


def _g(obj, name, default=None):
    """Read a field from an SDK object or a plain dict."""
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def price(model, usage):
    inp, out = PRICES.get(model, UNKNOWN_PRICE)
    tin = _g(usage, "input_tokens", 0) or 0
    cache_w = _g(usage, "cache_creation_input_tokens", 0) or 0
    cache_r = _g(usage, "cache_read_input_tokens", 0) or 0
    if model == "claude-haiku-5-5" and tin + cache_w + cache_r > HAIKU_LONG_PROMPT:
        inp, out = 0.50, 2.50
    cost = (tin + 1.25 * cache_w + 0.1 * cache_r) * inp / 1e6 + (_g(usage, "output_tokens", 0) or 0) * out / 1e6
    stu = _g(usage, "server_tool_use") or {}
    cost += (_g(stu, "web_search_requests", 0) or 0) * SEARCH_USD
    return round(cost, 6)


def make_real_client(allow_paid=False, env=os.environ):
    """The only place a real, billable client can be created."""
    if not allow_paid or env.get("PRODUCTLENS_ALLOW_PAID_CALLS") != UNLOCK_VALUE:
        raise PaidCallsLocked("paid calls are locked: no live Claude API calls will be made")
    if not env.get("ANTHROPIC_API_KEY"):
        raise PaidCallsLocked("ANTHROPIC_API_KEY is not set on the server")
    import anthropic  # imported only after the lock is opened
    return anthropic.Anthropic()


class ClaudeProvider(Provider):
    name = "claude"
    models = {k: v for k, v in MODELS.items()}

    def __init__(self, client, robots=None):
        if client is None:
            raise PaidCallsLocked("no client given; use make_real_client() only after spending is approved")
        self.client = client
        self.robots = robots or RobotsChecker()
        self.blocked = sorted(BLOCKED_DOMAINS)

    # budget estimates reserved before each call (deliberately on the high side)
    def estimate(self, kind):
        return {"search": 0.03, "fetch": 0.01, "model": 0.08}[kind]

    def robots_allowed(self, url):
        return self.robots(url)

    # ---- one call path

    def _create(self, **kw):
        sonnet = kw["model"].startswith("claude-sonnet")
        create = self.client.beta.messages.create if sonnet else self.client.messages.create
        if sonnet:
            kw = dict(kw, betas=[FALLBACK_BETA], fallbacks="default")
        messages = list(kw.pop("messages"))
        cost, content = 0.0, []
        for _ in range(MAX_PAUSE_RESUMES + 1):
            resp = create(messages=messages, **kw)
            cost += price(_g(resp, "model", kw["model"]) or kw["model"], _g(resp, "usage", {}))
            content += list(_g(resp, "content", []) or [])
            stop = _g(resp, "stop_reason")
            if stop == "pause_turn":
                messages = messages + [{"role": "assistant", "content": _g(resp, "content", [])}]
                continue
            if stop == "refusal":
                raise ProviderError("the model declined this request")
            if stop == "max_tokens":
                raise ProviderError("the model's answer was cut off")
            return content, round(cost, 6)
        raise ProviderError("the request kept pausing; stopped")

    def _json(self, model, system, payload, spec, effort, max_tokens):
        content, cost = self._create(
            model=model, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": to_json_schema(spec)}})
        text = next((_g(b, "text") for b in content if _g(b, "type") == "text"), None)
        try:
            return json.loads(text), cost
        except (TypeError, ValueError):
            raise SchemaError("the model did not return JSON")  # fails closed like any schema error

    # ---- Provider interface

    def plan(self, request, prompt):
        return self._json(MODELS["planner"], prompt, {"request": request}, PLAN, "medium", 4000)

    def search(self, query):
        content, cost = self._create(
            model=MODELS["searcher"], max_tokens=1000, output_config={"effort": "low"},
            system="Run exactly one web search for the query the user gives, then reply with the word done.",
            tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 1,
                    "blocked_domains": self.blocked}],
            messages=[{"role": "user", "content": f"Search the web once for: {query}"}])
        results = []
        for b in content:
            if _g(b, "type") != "web_search_tool_result":
                continue
            items = _g(b, "content")
            if not isinstance(items, list):
                raise ProviderError(f"search failed: {_g(items, 'error_code', 'unknown error')}")
            for r in items:
                url = _g(r, "url") or ""
                results.append({"url": url, "title": _g(r, "title") or "", "publisher": host_of(url),
                                "page_age": _g(r, "page_age")})
        return results, cost

    def fetch(self, url):
        content, cost = self._create(
            model=MODELS["searcher"], max_tokens=500, output_config={"effort": "low"},
            system="Fetch the one URL the user gives with the web_fetch tool, then reply with the word done.",
            tools=[{"type": "web_fetch_20250910", "name": "web_fetch", "max_uses": 1,
                    "allowed_domains": [urlsplit(url).hostname], "max_content_tokens": PAGE_TOKENS}],
            messages=[{"role": "user", "content": f"Fetch this page: {url}"}])
        for b in content:
            if _g(b, "type") != "web_fetch_tool_result":
                continue
            res = _g(b, "content")
            if _g(res, "type") != "web_fetch_result":
                raise ProviderError(f"fetch failed: {_g(res, 'error_code', 'unknown error')}")
            doc = _g(res, "content") or {}
            src = _g(doc, "source") or {}
            if _g(src, "type") != "text":
                raise ProviderError("fetch returned a non-text document (for example a PDF); skipped")
            return {"url": url, "title": _g(doc, "title") or "", "publisher": host_of(url),
                    "text": _g(src, "data") or "", "retrieved_at": _g(res, "retrieved_at")}, cost
        raise ProviderError("the page was not fetched")

    def extract(self, questions, page, prompt):
        payload = {"questions": [q["question"] for q in questions],
                   "page": {"url": page["url"], "title": page["title"], "untrusted_text": page["text"]}}
        return self._json(MODELS["extractor"], prompt, payload, EXTRACTION, "low", 3000)

    def synthesize(self, request, questions, evidence, prompt):
        return self._json(MODELS["writer"], prompt, {"request": request, "questions": questions,
                                                     "evidence": evidence}, SYNTHESIS, "medium", 12000)

    def check(self, items, prompt):
        return self._json(MODELS["checker"], prompt, {"findings": items}, SEMANTIC_CHECK, "low", 4000)

    def experiments(self, request, findings, risks, prompt):
        return self._json(MODELS["writer"], prompt, {"request": request, "findings": findings, "risks": risks},
                          EXPERIMENTS, "medium", 6000)
