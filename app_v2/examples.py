"""Example briefs for demo mode, built at start-up by the real engine from synthetic fixtures.

They are labelled as synthetic everywhere they appear: the data is invented to show the workflow and the checks,
and nothing in them is real research. A fixed clock makes them identical on every start (same hash).
"""

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from engine.providers import FIXTURES, FixtureProvider
from engine.run import Engine
from engine.store import FileStore

EXAMPLE_CLOCK = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
SLUGS = {"checkout-fixture": "saved-cart-reminders"}


def build_examples():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for path in sorted(FIXTURES.glob("*.json")):
            provider = FixtureProvider(path)
            slug = SLUGS.get(path.stem, path.stem)
            eng = Engine(FileStore(Path(tmp) / slug), provider, clock=lambda: EXAMPLE_CLOCK)
            eng.create(provider.data["request"], mode="fixture", run_id=slug)
            eng.plan(slug)
            eng.approve_plan(slug, approved_by="example (synthetic data)")
            out[slug] = eng.research(slug)
    return out


def summary(slug, brief):
    labels = {}
    for sec in brief["sections"].values():
        for f in sec:
            labels[f["label"]] = labels.get(f["label"], 0) + 1
    return {"id": slug, "product": brief["request"]["product"], "feature": brief["request"]["feature"],
            "objective": brief["request"]["objective"], "status": brief["meta"]["status"],
            "synthetic": brief["meta"]["mode"] == "fixture", "labels": labels,
            "sources": len(brief["sources"]), "issues": len(brief["issues"]),
            "created_at": brief["meta"]["created_at"]}
