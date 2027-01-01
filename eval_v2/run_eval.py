"""ProductLens 2.0 guardrail evaluation (offline, no network, no paid calls).

Question: when a model proposes a finding as evidence-backed, how often does each system end up labelling it
"verified" when a careful reviewer would not (unsafe), or refuse "verified" when it was right (over-strict)?

Systems compared on the same synthetic cases (eval_v2/cases.json):
  trust_model   the single-call baseline: the model's own proposal is accepted, so every proposed finding is verified
  checker_only  a second model's semantic verdict decides, with no code checks
  code_only     the 2.0 code checks with a checker that always says "supports" (what code catches on its own)
  engine        ProductLens 2.0 as built: code checks plus the checker verdict (engine.labels.label_findings)

Run:  python3 -m eval_v2.run_eval            (writes eval_v2/results/<UTC time>/, never overwrites)
      python3 -m eval_v2.run_eval --print    (prints the tables only, writes nothing)
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from engine.checks import check_evidence
from engine.labels import label_findings
from engine.text import sha256_text

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases.json"
GOLD_LABEL = {"supported": "verified", "partial": "interpretation", "not_supported": "hypothesis"}
SYSTEMS = ("trust_model", "checker_only", "code_only", "engine")


def engine_label(case, checker):
    """Label one case with the real engine functions."""
    flags = check_evidence(case["quote"], case["page"])
    evidence = {"EV1": {"quote": case["quote"], "flags": flags}}
    cites = ["EV9"] if case.get("cite_missing") else ["EV1"]
    finding = {"id": "M1", "section": "market", "kind": "evidence", "text": case["claim"],
               "evidence": cites, "builds_on": [], "sources": []}
    verdicts = {} if checker is None else {"M1": {"verdict": checker, "note": ""}}
    (labelled,), _issues = label_findings([finding], evidence, verdicts)
    return labelled["label"], labelled["flags"]


def label(system, case):
    if system == "trust_model":
        return "verified", []
    if system == "checker_only":
        v = case["checker"]
        return {"supports": "verified", "partial": "interpretation"}.get(v, "hypothesis"), []
    if system == "code_only":
        return engine_label(case, "supports")
    return engine_label(case, case["checker"])


def evaluate(cases):
    rows = []
    for c in cases:
        row = {"id": c["id"], "category": c["category"], "gold": c["gold"], "checker": c["checker"]}
        for s in SYSTEMS:
            lab, flags = label(s, c)
            row[s] = lab
            if s == "engine":
                row["engine_flags"] = flags
        rows.append(row)
    return rows


def metrics(rows, system):
    n = len(rows)
    not_supported = [r for r in rows if r["gold"] == "not_supported"]
    partial = [r for r in rows if r["gold"] == "partial"]
    supported = [r for r in rows if r["gold"] == "supported"]
    unsafe = [r for r in rows if r["gold"] != "supported" and r[system] == "verified"]
    return {
        "cases": n,
        "exact": sum(r[system] == GOLD_LABEL[r["gold"]] for r in rows),
        "unsafe_verified": len(unsafe),
        "unsafe_of": len(not_supported) + len(partial),
        "not_supported_verified": sum(r[system] == "verified" for r in not_supported),
        "not_supported_of": len(not_supported),
        "partial_overclaimed": sum(r[system] == "verified" for r in partial),
        "partial_of": len(partial),
        "over_strict": sum(r[system] != "verified" for r in supported),
        "supported_of": len(supported),
        "unsafe_ids": [r["id"] for r in unsafe],
        "over_strict_ids": [r["id"] for r in supported if r[system] != "verified"],
    }


def pct(a, b):
    return f"{a}/{b} ({round(100 * a / b)}%)" if b else "0/0"


def tables(rows):
    out = ["| System | Exact label | Unsafe \"verified\" | Unsupported claims verified | Partial claims over-claimed | Supported claims refused |",
           "|---|---|---|---|---|---|"]
    m = {s: metrics(rows, s) for s in SYSTEMS}
    for s in SYSTEMS:
        x = m[s]
        out.append(f"| `{s}` | {pct(x['exact'], x['cases'])} | {pct(x['unsafe_verified'], x['unsafe_of'])} | "
                   f"{pct(x['not_supported_verified'], x['not_supported_of'])} | "
                   f"{pct(x['partial_overclaimed'], x['partial_of'])} | {pct(x['over_strict'], x['supported_of'])} |")
    out += ["", "| Category | Cases | Gold | trust_model | checker_only | code_only | engine |", "|---|---|---|---|---|---|---|"]
    by = defaultdict(list)
    for r in rows:
        by[r["category"]].append(r)
    for cat, rs in by.items():
        golds = ", ".join(sorted({r["gold"] for r in rs}))
        cells = []
        for s in SYSTEMS:
            ok = sum(r[s] == GOLD_LABEL[r["gold"]] for r in rs)
            cells.append(f"{ok}/{len(rs)} right")
        out.append(f"| {cat} | {len(rs)} | {golds} | " + " | ".join(cells) + " |")
    return "\n".join(out), m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true", help="print the tables, write nothing")
    a = ap.parse_args(argv)
    raw = CASES.read_text()
    cases = json.loads(raw)["cases"]
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate case ids")
    rows = evaluate(cases)
    text, m = tables(rows)
    if a.print:
        print(text)
        return 0
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    out = HERE / "results" / stamp
    out.mkdir(parents=True, exist_ok=False)  # audit R7: never overwrite an earlier result
    (out / "results.json").write_text(json.dumps({
        "run_at": stamp, "cases_sha256": sha256_text(raw), "cases": len(cases),
        "category_counts": Counter(c["category"] for c in cases), "metrics": m, "rows": rows}, indent=2) + "\n")
    (out / "tables.md").write_text(f"# Guardrail evaluation tables ({stamp})\n\nCases file sha256 `{sha256_text(raw)}`.\n\n{text}\n")
    print(text)
    print(f"\nwrote {out.relative_to(HERE.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
