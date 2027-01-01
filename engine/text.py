"""Text helpers shared by the checks, hashing and renderers."""

import hashlib
import json
import re

_WS = re.compile(r"\s+")
# Typographic variants that HTML-to-text conversion produces. Quotes are compared after mapping these,
# and after collapsing whitespace; nothing else is normalised.
_TYPO = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u00a0": " ", "\u2009": " ", "\u202f": " ",
})
CONTROL = re.compile(r"[\x00-\x1f\x7f\u2028\u2029]")


def norm_ws(text):
    return _WS.sub(" ", text or "").strip()


def norm_quote(text):
    """The only normalisation allowed when matching a quote against page text."""
    return norm_ws((text or "").translate(_TYPO))


def has_control(text):
    return bool(CONTROL.search(text or ""))


def canonical(obj):
    """Deterministic JSON used for every hash."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


_STOP = frozenset("a an the of to in on for and or is are was were be by with at as that this it its".split())


def _stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w


def tokens(text):
    """Content words, lower-cased, with stop words dropped and a plain plural 's' removed."""
    return {_stem(w) for w in re.findall(r"[a-z0-9%]+", norm_quote(text).lower()) if w not in _STOP}


def similarity(a, b):
    """Jaccard similarity of word tokens; used to catch near-duplicate findings."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


# ---- numbers (ported from the academic productlens/checks.py, unchanged in behaviour)

NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?:\s?%|\s?percent)?", re.I)
_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
          "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_WORD_PCT = re.compile(
    r"\b(?:(?P<hundred>(?:one|a)[\s-]+hundred)"
    r"|(?P<tens>" + "|".join(_TENS) + r")(?:[\s-]+(?P<unit>" + "|".join(_UNITS[1:10]) + r"))?"
    r"|(?P<small>" + "|".join(_UNITS) + r"))"
    r"(?P<sep>\s*-?\s*)(?P<pct>per\s?cent)\b", re.I)


def _spelled_value(m):
    if m.group("hundred"):
        return 100
    if m.group("tens"):
        v = (_TENS.index(m.group("tens").lower()) + 2) * 10
        return v + (_UNITS.index(m.group("unit").lower()) if m.group("unit") else 0)
    return _UNITS.index(m.group("small").lower())


def spelled_to_digits(text):
    return _WORD_PCT.sub(lambda m: f"{_spelled_value(m)} percent", text or "")


def numbers_in(text):
    """'1,000' -> '1000', '35 percent' -> '35%', 'Sixty-three percent' -> '63%'."""
    out = set()
    for m in NUMBER.finditer(spelled_to_digits(text)):
        tok = m.group(0).lower().replace(" ", "")
        pct = tok.endswith("%") or tok.endswith("percent")
        tok = tok.replace("percent", "").rstrip("%").replace(",", "")
        if tok.endswith(".0"):
            tok = tok[:-2]
        out.add(tok + ("%" if pct else ""))
    return out


def missing_numbers(claim_text, quotes):
    """Numbers in the claim that appear in none of the quotes (a % in the claim may match a bare number)."""
    have = set()
    for q in quotes:
        have |= numbers_in(q)
    bare = {n.rstrip("%") for n in have}
    return sorted(n for n in numbers_in(claim_text) if n not in have and n.rstrip("%") not in bare)
