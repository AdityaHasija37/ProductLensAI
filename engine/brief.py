"""Assemble the brief: one JSON document from which every export is rendered.

The integrity hash is the sha256 of the canonical JSON of the whole brief without the hash field, so a change to
any excerpt, caveat, label, issue or review note changes it (audit R3).
"""

from datetime import date

from . import __version__
from .checks import experiment_problems
from .policy import quality_tier
from .schema import SECTIONS
from .text import canonical, norm_ws, sha256_text

FORMAT = "productlens-brief/2"
OLD_SOURCE_DAYS = 3 * 365
STRENGTH_RULE = ("strong: at least 6 verified findings from at least 3 sources; "
                 "moderate: at least 2 verified findings from at least 2 sources; otherwise weak")
SEVERITY_ORDER = {"blocking": 0, "warning": 1}


def seal(brief):
    body = {k: v for k, v in brief.items() if k != "sha256"}
    brief["sha256"] = sha256_text(canonical(body))
    return brief


def hash_ok(brief):
    body = {k: v for k, v in brief.items() if k != "sha256"}
    return brief.get("sha256") == sha256_text(canonical(body))


def _strength(verified, ev_by_id, partial):
    sources = {ev_by_id[i]["url"] for f in verified for i in f["evidence"] if i in ev_by_id}
    n, s = len(verified), len(sources)
    if partial:
        level = "incomplete"
    elif n >= 6 and s >= 3:
        level = "strong"
    elif n >= 2 and s >= 2:
        level = "moderate"
    else:
        level = "weak"
    return {"level": level, "verified_findings": n, "distinct_sources": s, "rule": STRENGTH_RULE}


def _sources(read, assembled_on):
    """Sources are pages that gave at least one quote that passed the checks."""
    passed_by_url = {}
    for e in read["evidence"]:
        if not e["flags"]:
            passed_by_url.setdefault(e["url"], []).append(e)
    sources, url_to_sid, unused = [], {}, []
    for p in read["pages"]:
        exs = passed_by_url.get(p["url"])
        if not exs:
            unused.append({"url": p["url"], "title": norm_ws(p["title"])})
            continue
        sid = f"S{len(sources) + 1}"
        url_to_sid[p["url"]] = sid
        published = next((e["published"] for e in exs if e["published"]), None)
        age = (assembled_on - date.fromisoformat(published)).days if published else None
        tier = quality_tier(p["url"])
        caveats = []
        if published is None:
            caveats.append("publication date unknown")
        elif age > OLD_SOURCE_DAYS:
            caveats.append("published more than 3 years before it was read")
        if tier == "forum or community":
            caveats.append("forum or community post: individual experience, not a measured result")
        elif tier == "not classified":
            caveats.append("publisher type not reviewed")
        sources.append({
            "id": sid, "title": norm_ws(p["title"]), "publisher": norm_ws(p["publisher"]), "url": p["url"],
            "accessed": p["accessed"], "published": published, "age_days": age, "quality": tier,
            "caveats": caveats,
            "excerpts": [{"id": e["id"], "quote": e["quote"], "relevance": e["relevance"]} for e in exs],
        })
    return sources, url_to_sid, unused


def assemble(state, steps, partial=None):
    assembled_at = state["updated_at"]
    assembled_on = date.fromisoformat(assembled_at[:10])
    read = steps.get("read") or {"pages": [], "evidence": [], "refused": [], "problems": []}
    disc = steps.get("discover") or {"queries": [], "candidates": [], "refused": []}
    syn = steps.get("synthesize")
    chk = steps.get("semantic_check")
    exps = steps.get("experiments")
    ev_by_id = {e["id"]: e for e in read["evidence"]}

    sources, url_to_sid, unused = _sources(read, assembled_on)
    findings = chk["findings"] if chk else []
    for f in findings:
        f["sources"] = sorted({url_to_sid[ev_by_id[i]["url"]] for i in f["evidence"] + f["builds_on"]
                               if i in ev_by_id and ev_by_id[i]["url"] in url_to_sid})
    by_section = {s: [f for f in findings if f["section"] == s] for s in SECTIONS}
    verified = [f for f in findings if f["label"] == "verified"]

    risks = []
    if syn:
        passed = {i for i, e in ev_by_id.items() if not e["flags"]}
        ranked = sorted(syn["risks"], key=lambda r: -r["likelihood"] * r["impact"])
        for n, r in enumerate(ranked, 1):
            risks.append(dict(r, id=f"R{n}", score=r["likelihood"] * r["impact"],
                              evidence=[i for i in r["evidence"] if i in passed]))

    experiments = []
    for n, x in enumerate((exps or {}).get("experiments", []), 1):
        experiments.append(dict(x, id=f"E{n}", problems=experiment_problems(x)))

    issues = []
    if partial:
        issues.append({"type": "partial", "severity": "blocking", "refs": [],
                       "message": f"Research stopped during '{partial['step']}': {partial['message']}. "
                                  "This brief is incomplete and cannot be finalized."})
    for i in (chk["issues"] if chk else []):
        issues.append(dict(i, severity="warning"))
    for x in experiments:
        if x["problems"]:
            issues.append({"type": "experiment", "severity": "warning", "refs": [x["id"]],
                           "message": f"{x['id']} is not yet measurable: {'; '.join(x['problems'])}."})
    for p in read["problems"]:
        issues.append({"type": p["type"], "severity": "warning", "refs": [p["url"]], "message": p["message"]})
    if chk and not verified:
        issues.append({"type": "no_verified_findings", "severity": "warning", "refs": [],
                       "message": "No finding could be verified against its sources."})
    issues.sort(key=lambda i: SEVERITY_ORDER[i["severity"]])
    for n, i in enumerate(issues, 1):
        i["id"] = f"I{n}"

    brief = {
        "format": FORMAT,
        "meta": {
            "run_id": state["run_id"], "status": "partial" if partial else "needs_review", "mode": state["mode"],
            "engine_version": __version__, "created_at": state["created_at"], "assembled_at": assembled_at,
            "provider": state["provider"], "models": state["models"], "prompt_pins": state["prompt_pins"],
            "plan_approved_by": state["plan_approved_by"],
            "note": ("Fixture dry run: synthetic data used to test the engine. Nothing in it is real research."
                     if state["mode"] == "fixture" else None),
        },
        "request": state["request"],
        "plan": state["plan"],
        "summary": {
            "key_findings": [{"id": f["id"], "text": f["text"]} for f in verified[:5]],
            "evidence_strength": _strength(verified, ev_by_id, partial),
            "opportunities": syn["opportunities"] if syn else [],
            "top_risks": [{"id": r["id"], "scenario": r["scenario"], "score": r["score"]} for r in risks[:3]],
            "unknowns": (syn["unknowns"] if syn else []) + [f["text"] for f in findings if f["label"] == "unknown"],
        },
        "sections": by_section,
        "risks": risks,
        "experiments": experiments,
        "sources": sources,
        "excluded": {
            "refused_urls": disc["refused"] + read["refused"],
            "rejected_quotes": [{"id": e["id"], "url": e["url"], "quote": e["quote"], "flags": e["flags"]}
                                for e in read["evidence"] if e["flags"]],
            "pages_without_usable_quotes": unused,
            "merged_duplicates": syn["merged"] if syn else [],
        },
        "issues": issues,
        "review": None,
        "usage": dict(state["usage"]),
    }
    return seal(brief)
