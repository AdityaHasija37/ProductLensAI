"""Deterministic checks. Code, not the model, decides what counts as verified evidence."""

import re

from .text import missing_numbers, norm_quote

# A threshold must contain a number with a unit, e.g. "+2 percentage points", "≥ 5%", "-10 seconds", "1.5x".
_THRESHOLD = re.compile(
    r"[-+±≥≤<>]?\s*\d+(?:[.,]\d+)?\s*"
    r"(%|pp\b|percentage points?|percent\b|x\b|×|seconds?\b|secs?\b|ms\b|minutes?\b|days?\b|"
    r"users?\b|orders?\b|sessions?\b|points?\b|stars?\b|\$|usd\b|nps\b)",
    re.I,
)


def quote_in_page(quote, page_text):
    return bool(quote) and norm_quote(quote) in norm_quote(page_text)


def check_evidence(quote, page_text):
    """Flags for one extracted quote against the stored page text. Empty list = passes."""
    flags = []
    if not quote_in_page(quote, page_text):
        flags.append("quote_not_in_page")
    return flags


def check_finding_numbers(text, quotes):
    missing = missing_numbers(text, quotes)
    return ["number_not_in_quote:" + ",".join(missing)] if missing else []


def experiment_problems(exp):
    """Audit R10: a schema-valid experiment can still be unmeasurable. These are the code checks."""
    problems = []
    if not _THRESHOLD.search(exp["threshold"]):
        problems.append("threshold has no number with a unit")
    rule = exp["decision_rule"].lower()
    nums = re.findall(r"\d+(?:[.,]\d+)?", exp["threshold"])
    if nums and not any(n in exp["decision_rule"] for n in nums) and "threshold" not in rule:
        problems.append("decision rule does not refer to the threshold")
    if not any(w in rule for w in ("if ", "ship", "stop", "roll", "keep", "revert", "launch", "iterate")):
        problems.append("decision rule does not say what to do")
    if norm_quote(exp["primary_metric"]).lower() in {g.lower() for g in exp["guardrails"]}:
        problems.append("guardrail repeats the primary metric")
    return problems
