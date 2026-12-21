"""Final labels and open issues, decided by code.

Model proposal -> final label:
- "evidence"        -> verified, only if every cited evidence item passed the code checks, every number in the
                       finding is in a cited quote, and the semantic check says the quotes support it;
                       "partial" support makes it an interpretation; anything else makes it a hypothesis.
- "interpretation"  -> interpretation, only if it builds on evidence that passed the checks.
- "hypothesis", "unknown" stay as they are.
Labels are stored in a structured field; they are never parsed out of model text (audit R1).
"""

from .checks import check_finding_numbers
from .text import similarity

FINAL_KINDS = ("verified", "interpretation", "hypothesis", "unknown")
PREFIX = {"market": "M", "customer": "C", "risk": "K"}
DUPLICATE_THRESHOLD = 0.8
_FLAG_TEXT = {
    "evidence_failed_checks": "a cited quote failed the exact-match check",
    "no_evidence_cited": "no evidence was cited",
    "not_semantically_checked": "it was not semantically checked",
    "semantic_contradicts": "the source appears to say otherwise",
    "semantic_unrelated": "the quote does not address the claim",
    "no_verified_basis": "none of its evidence passed the checks",
    "partial_support": "the quote supports only part of it",
}


def flag_text(flag):
    """Plain-language reason for a flag, used in issue messages."""
    name, _, detail = flag.partition(":")
    if name == "number_not_in_quote":
        return f"{detail} is not in the cited quote"
    if name == "unknown_evidence":
        return f"it cites evidence that does not exist ({detail})"
    return _FLAG_TEXT.get(name, flag)


def dedupe(findings):
    """Drop near-duplicate findings (same claim repeated in several sections, stranger-run S4)."""
    kept, merged = [], []
    for f in findings:
        dup = next((k for k in kept if similarity(k["text"], f["text"]) >= DUPLICATE_THRESHOLD), None)
        if dup is None:
            kept.append(f)
        else:
            merged.append((f, dup))
    return kept, merged


def assign_ids(findings):
    """Code assigns ids in section order; any id the model may have used is ignored."""
    counters = {s: 0 for s in PREFIX}
    out = []
    for f in findings:
        counters[f["section"]] += 1
        out.append(dict(f, id=f"{PREFIX[f['section']]}{counters[f['section']]}"))
    return out


def _usable(ids, evidence):
    known = [i for i in ids if i in evidence]
    return known, [i for i in known if not evidence[i]["flags"]], [i for i in ids if i not in evidence]


def label_findings(findings, evidence, verdicts):
    """findings: id-assigned synthesis findings. evidence: {EVn: {"quote", "flags", ...}}.
    verdicts: {finding_id: {"verdict", "note"}} from the semantic check. Returns (labelled, issues)."""
    labelled, issues = [], []
    for f in findings:
        flags, final = [], f["kind"]
        ids = f["evidence"] if f["kind"] == "evidence" else f["builds_on"]
        known, passed, unknown_ids = _usable(ids, evidence)
        if unknown_ids:
            flags.append("unknown_evidence:" + ",".join(unknown_ids))
        verdict = verdicts.get(f["id"], {}).get("verdict")

        if f["kind"] == "evidence":
            final = "verified"
            if not ids:
                flags.append("no_evidence_cited")
            if len(passed) != len(ids):
                flags.append("evidence_failed_checks")
            flags += check_finding_numbers(f["text"], [evidence[i]["quote"] for i in passed])
            if verdict is None:
                flags.append("not_semantically_checked")
            elif verdict == "partial":
                flags.append("partial_support")
            elif verdict in ("contradicts", "unrelated"):
                flags.append(f"semantic_{verdict}")
            if any(not fl.startswith("partial_support") for fl in flags):
                final = "hypothesis"
            elif flags:
                final = "interpretation"
        elif f["kind"] == "interpretation":
            if not passed:
                flags.append("no_verified_basis")
            flags += check_finding_numbers(f["text"], [evidence[i]["quote"] for i in passed])
            if verdict in ("contradicts", "unrelated"):
                flags.append(f"semantic_{verdict}")
            final = "hypothesis" if flags else "interpretation"
        else:
            known, passed = [], []

        if verdict == "contradicts":
            issues.append({"type": "contradiction", "refs": [f["id"]],
                           "message": f"{f['id']}: the cited source appears to contradict this finding, "
                                      f"so it is labelled {final}."})
        elif f["kind"] in ("evidence", "interpretation") and final == "hypothesis":
            issues.append({"type": "downgraded", "refs": [f["id"]],
                           "message": f"{f['id']} was proposed as {f['kind']} but labelled hypothesis: "
                                      f"{'; '.join(flag_text(x) for x in flags)}."})
        labelled.append(dict(f, label=final, flags=flags, evidence=passed if f["kind"] == "evidence" else [],
                             builds_on=passed if f["kind"] == "interpretation" else []))
    return labelled, issues
