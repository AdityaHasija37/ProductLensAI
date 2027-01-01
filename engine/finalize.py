"""Review, finalize, export and verify.

A brief is finalized only when a named reviewer has acknowledged every open issue by id, each with a note
(audit R9). Partial briefs cannot be finalized. `verify` recomputes the hash and re-renders both exports from
brief.json, so an edited export or an edited brief is caught (audit R3, S3).
"""

import json
from pathlib import Path

from .brief import hash_ok, seal
from .render import to_html, to_markdown
from .schema import S, SchemaError, validate

EXPORTS = {"brief.md": to_markdown, "brief.html": to_html}


class FinalizeError(RuntimeError):
    pass


def export(store, run_id, brief):
    """Write brief.json and every rendering of it; returns the export folder."""
    path = store.save_export(run_id, "brief.json", json.dumps(brief, indent=1, sort_keys=True, ensure_ascii=False))
    for name, fn in EXPORTS.items():
        store.save_export(run_id, name, fn(brief))
    return path.parent


def finalize_brief(brief, *, reviewer, review_seconds, acknowledgements, now):
    """Return a finalized copy of a review-draft brief. Raises FinalizeError unless every rule holds."""
    if not isinstance(brief, dict) or not hash_ok(brief):
        raise FinalizeError("the brief is missing or does not match its hash")
    status = brief.get("meta", {}).get("status")
    if status == "partial":
        raise FinalizeError("a partial brief cannot be finalized: research did not finish")
    if status != "needs_review":
        raise FinalizeError(f"cannot finalize a brief that is {status}")
    if any(i["severity"] == "blocking" for i in brief["issues"]):
        raise FinalizeError("the brief has a blocking issue")
    try:
        reviewer = validate(reviewer, S(80), "$.reviewer")
        if not isinstance(acknowledgements, dict):
            raise SchemaError("$.acknowledgements: expected an object")
        notes = {k: validate(v, S(300), f"$.acknowledgements.{k}") for k, v in acknowledgements.items()}
    except SchemaError as e:
        raise FinalizeError(str(e))
    if isinstance(review_seconds, bool) or not isinstance(review_seconds, int) or not 0 <= review_seconds <= 86400:
        raise FinalizeError("review_seconds must be a whole number of seconds")
    open_ids = [i["id"] for i in brief["issues"]]
    missing = [i for i in open_ids if i not in notes]
    unknown = sorted(set(notes) - set(open_ids))
    if missing or unknown:
        raise FinalizeError(f"acknowledge every open issue exactly: missing {missing}, unknown {unknown}")
    out = json.loads(json.dumps(brief))
    out["meta"]["status"] = "finalized"
    out["review"] = {"reviewer": reviewer, "review_seconds": review_seconds, "finalized_at": now,
                     "acknowledgements": [{"issue": i, "note": notes[i]} for i in open_ids]}
    return seal(out)


def finalize(store, run_id, *, reviewer, review_seconds, acknowledgements, now):
    state = store.load_state(run_id)
    if state["status"] == "partial":
        raise FinalizeError("a partial brief cannot be finalized: research did not finish")
    if state["status"] != "needs_review":
        raise FinalizeError(f"cannot finalize a run that is {state['status']}")
    brief = finalize_brief(store.load_step(run_id, "assemble"), reviewer=reviewer, review_seconds=review_seconds,
                           acknowledgements=acknowledgements, now=now)
    store.save_step(run_id, "final", brief)
    state.update(status="finalized", final_sha256=brief["sha256"], updated_at=now)
    store.save_state(run_id, state)
    return brief, export(store, run_id, brief)


def verify(folder):
    """Return a list of problems with an export folder; an empty list means it verifies."""
    folder = Path(folder)
    try:
        brief = json.loads((folder / "brief.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return [f"brief.json unreadable: {e}"]
    problems = [] if hash_ok(brief) else ["brief.json does not match its sha256"]
    for name, fn in EXPORTS.items():
        p = folder / name
        if not p.exists():
            problems.append(f"{name} is missing")
        elif p.read_text(encoding="utf-8") != fn(brief):
            problems.append(f"{name} does not match a fresh rendering of brief.json")
    return problems
