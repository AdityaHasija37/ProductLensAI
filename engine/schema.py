"""Strict schemas for everything a model returns. Anything that does not match fails closed (audit R2).

Rules for every model output:
- unknown keys, missing keys, wrong types and values outside an enum are errors (no silent defaults);
- strings are single-line: control characters, including line breaks, are rejected (audit R1);
- ids are never taken from the model: code assigns them (see labels.py).
"""

import re

from .text import has_control

SECTIONS = ("market", "customer", "risk")
KINDS = ("evidence", "interpretation", "hypothesis", "unknown")
VERDICTS = ("supports", "partial", "contradicts", "unrelated")
RELEVANCE = ("high", "medium", "low")
MAX_EXCERPT = 300  # characters stored per quote (licensing: short attributed excerpts only)

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class SchemaError(ValueError):
    """A model output did not match its schema. The step fails closed."""


class _Opt:
    def __init__(self, spec):
        self.spec = spec


def Opt(spec):
    return _Opt(spec)


def S(max_len=500, min_len=1):
    return ("str", min_len, max_len)


def E(*values):
    return ("enum", values)


def I(lo, hi):
    return ("int", lo, hi)


def L(spec, lo=0, hi=50):
    return ("list", spec, lo, hi)


def O(**fields):
    return ("obj", fields)


DATE_OR_NULL = ("date",)


def validate(value, spec, path="$"):
    kind = spec[0]
    if kind == "str":
        _, lo, hi = spec
        if not isinstance(value, str):
            raise SchemaError(f"{path}: expected a string")
        if has_control(value):
            raise SchemaError(f"{path}: control characters or line breaks are not allowed")
        if not (lo <= len(value.strip()) and len(value) <= hi):
            raise SchemaError(f"{path}: length must be {lo}-{hi} characters")
        return value.strip()
    if kind == "enum":
        if value not in spec[1]:
            raise SchemaError(f"{path}: {value!r} is not one of {list(spec[1])}")
        return value
    if kind == "int":
        _, lo, hi = spec
        if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
            raise SchemaError(f"{path}: expected an integer {lo}-{hi}")
        return value
    if kind == "date":
        if value is None:
            return None
        if not isinstance(value, str) or not _DATE.match(value):
            raise SchemaError(f"{path}: expected YYYY-MM-DD or null")
        return value
    if kind == "list":
        _, item, lo, hi = spec
        if not isinstance(value, list):
            raise SchemaError(f"{path}: expected a list")
        if not lo <= len(value) <= hi:
            raise SchemaError(f"{path}: expected {lo}-{hi} items, got {len(value)}")
        return [validate(v, item, f"{path}[{i}]") for i, v in enumerate(value)]
    if kind == "obj":
        fields = spec[1]
        if not isinstance(value, dict):
            raise SchemaError(f"{path}: expected an object")
        extra = sorted(set(value) - set(fields))
        if extra:
            raise SchemaError(f"{path}: unexpected keys {extra}")
        out = {}
        for name, fspec in fields.items():
            optional = isinstance(fspec, _Opt)
            inner = fspec.spec if optional else fspec
            if name not in value:
                if optional:
                    continue
                raise SchemaError(f"{path}.{name}: missing")
            out[name] = validate(value[name], inner, f"{path}.{name}")
        return out
    raise AssertionError(f"unknown spec {spec!r}")


# ---- the request a PM types (validated the same way: it is untrusted input)

REQUEST = O(
    product=S(120), feature=S(400), objective=S(300),
    audience=Opt(S(200)), constraints=Opt(S(300)),
)

# ---- model outputs, one schema per step

PLAN = O(questions=L(O(section=E(*SECTIONS), question=S(240), queries=L(S(160), 1, 2)), 3, 8))

EXTRACTION = O(items=L(O(
    question_index=I(0, 7),
    quote=S(MAX_EXCERPT),
    published=DATE_OR_NULL,
    relevance=E(*RELEVANCE),
), 0, 6))

SYNTHESIS = O(
    findings=L(O(
        section=E(*SECTIONS),
        kind=E(*KINDS),
        text=S(400),
        evidence=L(S(12), 0, 4),       # evidence ids, e.g. "EV3"; required for "evidence"
        builds_on=L(S(12), 0, 4),      # evidence ids an interpretation builds on
    ), 1, 24),
    risks=L(O(
        scenario=S(240), likelihood=I(1, 5), impact=I(1, 5),
        early_signal=S(200), mitigation=S(240), evidence=L(S(12), 0, 3),
    ), 1, 6),
    opportunities=L(S(240), 0, 5),
    unknowns=L(S(240), 0, 6),
)

SEMANTIC_CHECK = O(results=L(O(
    finding_ref=S(12),
    verdict=E(*VERDICTS),
    note=S(240),
), 0, 24))

EXPERIMENTS = O(experiments=L(O(
    hypothesis=S(300), audience=S(200), method=S(200), primary_metric=S(160),
    baseline=S(200), threshold=S(120), duration_days=I(1, 120),
    guardrails=L(S(160), 1, 4), decision_rule=S(300),
), 1, 4))


def to_json_schema(spec):
    """The JSON Schema sent to the model's structured-output mode. Length and range limits are not supported
    there, so they are left out; `validate` still enforces every limit on what comes back."""
    kind = spec[0]
    if kind == "str":
        return {"type": "string"}
    if kind == "enum":
        return {"type": "string", "enum": list(spec[1])}
    if kind == "int":
        return {"type": "integer"}
    if kind == "date":
        return {"anyOf": [{"type": "string", "format": "date"}, {"type": "null"}]}
    if kind == "list":
        return {"type": "array", "items": to_json_schema(spec[1])}
    if kind == "obj":
        props, required = {}, []
        for name, fspec in spec[1].items():
            optional = isinstance(fspec, _Opt)
            props[name] = to_json_schema(fspec.spec if optional else fspec)
            if not optional:
                required.append(name)
        return {"type": "object", "properties": props, "required": required, "additionalProperties": False}
    raise AssertionError(f"unknown spec {spec!r}")
