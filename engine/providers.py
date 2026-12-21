"""Providers do the paid or networked work. The engine only talks to this interface.

Each method returns (data, cost_usd). `data` from model methods is raw JSON that the engine validates.
FixtureProvider replays a recorded JSON file and makes no network calls; the Claude provider is Phase 2.
"""

import json
from pathlib import Path

FIXTURES = Path(__file__).with_name("fixtures")


class ProviderError(RuntimeError):
    pass


class Provider:
    name = "abstract"
    models = {}

    def estimate(self, kind):
        """Cost estimate used to reserve budget before a call."""
        return 0.0

    def robots_allowed(self, url):
        raise NotImplementedError

    def plan(self, request, prompt):
        raise NotImplementedError

    def search(self, query):
        raise NotImplementedError

    def fetch(self, url):
        raise NotImplementedError

    def extract(self, questions, page, prompt):
        raise NotImplementedError

    def synthesize(self, request, questions, evidence, prompt):
        raise NotImplementedError

    def check(self, items, prompt):
        raise NotImplementedError

    def experiments(self, request, findings, risks, prompt):
        raise NotImplementedError


class FixtureProvider(Provider):
    """Replays engine/fixtures/<name>.json. Costs are recorded in the fixture so budgets can be exercised."""

    name = "fixture"
    models = {"planner": "fixture", "extractor": "fixture", "writer": "fixture", "checker": "fixture"}

    def __init__(self, name_or_path="checkout-fixture"):
        p = Path(name_or_path)
        if not p.suffix:
            p = FIXTURES / f"{name_or_path}.json"
        self.data = json.loads(p.read_text(encoding="utf-8"))
        self.costs = self.data.get("costs", {})
        self.calls = []

    def _cost(self, kind):
        return float(self.costs.get(kind, 0.0))

    def estimate(self, kind):
        return self._cost(kind)

    def robots_allowed(self, url):
        return url not in self.data.get("robots_disallow", [])

    def plan(self, request, prompt):
        self.calls.append(("plan",))
        return self.data["plan"], self._cost("model")

    def search(self, query):
        self.calls.append(("search", query))
        return self.data["search"].get(query, []), self._cost("search")

    def fetch(self, url):
        self.calls.append(("fetch", url))
        page = self.data["pages"].get(url)
        if page is None:
            raise ProviderError(f"fetch failed: {url}")
        return dict(page, url=url), self._cost("fetch")

    def extract(self, questions, page, prompt):
        self.calls.append(("extract", page["url"]))
        return self.data["extract"].get(page["url"], {"items": []}), self._cost("model")

    def synthesize(self, request, questions, evidence, prompt):
        self.calls.append(("synthesize",))
        return self.data["synthesis"], self._cost("model")

    def check(self, items, prompt):
        self.calls.append(("check",))
        return self.data["check"], self._cost("model")

    def experiments(self, request, findings, risks, prompt):
        self.calls.append(("experiments",))
        return self.data["experiments"], self._cost("model")
