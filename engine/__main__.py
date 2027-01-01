"""Command line for the engine. Offline only in this phase.

  python3 -m engine dry-run [--fixture checkout-fixture] [--out out_v2]
  python3 -m engine finalize RUN_ID --reviewer NAME --seconds N --ack I1="note" ... [--out out_v2]
  python3 -m engine verify FOLDER
  python3 -m engine pin-prompts
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from . import prompts
from .finalize import FinalizeError, export, finalize, verify
from .providers import FixtureProvider
from .run import Engine
from .store import FileStore


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def cmd_dry_run(a):
    provider = FixtureProvider(a.fixture)
    store = FileStore(f"{a.out}/runs")
    eng = Engine(store, provider)
    run_id = eng.create(provider.data["request"], mode="fixture")
    eng.plan(run_id)
    eng.approve_plan(run_id, approved_by="dry run (automatic, no reviewer)")
    brief = eng.research(run_id)
    folder = export(store, run_id, brief)
    u = brief["usage"]
    print(f"run {run_id}: status {brief['meta']['status']}")
    print(f"  findings by label: {_label_counts(brief)}")
    print(f"  sources {len(brief['sources'])}, rejected quotes {len(brief['excluded']['rejected_quotes'])}, "
          f"refused urls {len(brief['excluded']['refused_urls'])}, open issues {len(brief['issues'])}")
    print(f"  usage: {u['searches']} searches, {u['fetches']} fetches, {u['model_calls']} model calls, "
          f"${u['cost_usd']:.2f} (fixture costs, not real spend)")
    print(f"  exports: {folder}")
    print(f"  sha256: {brief['sha256']}")


def _label_counts(brief):
    counts = {}
    for sec in brief["sections"].values():
        for f in sec:
            counts[f["label"]] = counts.get(f["label"], 0) + 1
    return counts


def cmd_finalize(a):
    acks = {}
    for item in a.ack:
        k, _, v = item.partition("=")
        acks[k.strip()] = v
    store = FileStore(f"{a.out}/runs")
    try:
        brief, folder = finalize(store, a.run_id, reviewer=a.reviewer, review_seconds=a.seconds,
                                 acknowledgements=acks, now=_now().isoformat())
    except FinalizeError as e:
        print(f"not finalized: {e}", file=sys.stderr)
        return 1
    print(f"finalized {a.run_id}: {folder}\n  sha256: {brief['sha256']}")


def cmd_verify(a):
    problems = verify(a.folder)
    print("verified: hash and both exports match" if not problems else "\n".join(problems))
    return 1 if problems else 0


def cmd_pin(a):
    print(json.dumps(prompts.pin_all(), indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m engine")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dry-run")
    d.add_argument("--fixture", default="checkout-fixture")
    d.add_argument("--out", default="out_v2")
    d.set_defaults(fn=cmd_dry_run)
    f = sub.add_parser("finalize")
    f.add_argument("run_id")
    f.add_argument("--reviewer", required=True)
    f.add_argument("--seconds", type=int, required=True)
    f.add_argument("--ack", action="append", default=[])
    f.add_argument("--out", default="out_v2")
    f.set_defaults(fn=cmd_finalize)
    v = sub.add_parser("verify")
    v.add_argument("folder")
    v.set_defaults(fn=cmd_verify)
    sub.add_parser("pin-prompts").set_defaults(fn=cmd_pin)
    a = p.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
