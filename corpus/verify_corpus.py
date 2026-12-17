#!/usr/bin/env python3
"""Re-check every corpus/<SID>/sources.json (standard library only).

Checks: required fields present, excerpt <= 25 words (whitespace split),
excerpt_words matches, source ids unique across the corpus, and, when
corpus_raw/<SID>/<id>.txt exists, that the whitespace-collapsed excerpt is a
substring of the raw text and page_sha256 matches it.
Exit code is non-zero on any failure.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "corpus"
RAW = ROOT / "corpus_raw"
MAX_WORDS = 25
TOP_FIELDS = ["scenario", "name", "feature", "objective", "sources"]
SRC_FIELDS = ["id", "publisher", "title", "url", "accessed", "published", "type",
              "excerpt", "excerpt_words", "page_sha256", "terms_note"]
TYPES = {"official", "research", "review", "other"}


def collapse(s):
    return " ".join(s.split())


def main():
    failures = []
    seen_ids = {}
    files = sorted(CORPUS.glob("S*/sources.json"))
    if not files:
        print("FAIL: no corpus/S*/sources.json files found")
        return 1
    raw_present = RAW.is_dir()
    total = 0
    for f in files:
        sid = f.parent.name
        errs = []
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            failures.append(f"{sid}: cannot parse JSON: {e}")
            print(f"{sid}: FAIL (bad JSON)")
            continue
        for k in TOP_FIELDS:
            if k not in data:
                errs.append(f"missing top-level field '{k}'")
        if data.get("scenario") != sid:
            errs.append(f"scenario field {data.get('scenario')!r} != folder {sid}")
        sources = data.get("sources") or []
        raw_checked = 0
        for s in sources:
            sid_ = s.get("id", "?")
            for k in SRC_FIELDS:
                if k not in s:
                    errs.append(f"{sid_}: missing field '{k}'")
            if s.get("type") not in TYPES:
                errs.append(f"{sid_}: bad type {s.get('type')!r}")
            if not str(sid_).startswith(sid + "-"):
                errs.append(f"{sid_}: id does not start with {sid}-")
            if sid_ in seen_ids:
                errs.append(f"{sid_}: duplicate id (also in {seen_ids[sid_]})")
            seen_ids[sid_] = sid
            ex = collapse(s.get("excerpt", ""))
            n = len(ex.split())
            if n == 0 or n > MAX_WORDS:
                errs.append(f"{sid_}: excerpt has {n} words (limit {MAX_WORDS})")
            if s.get("excerpt_words") != n:
                errs.append(f"{sid_}: excerpt_words {s.get('excerpt_words')} != {n}")
            if raw_present:
                rp = RAW / sid / f"{sid_}.txt"
                if not rp.exists():
                    errs.append(f"{sid_}: raw file missing ({rp.relative_to(ROOT)})")
                else:
                    raw = rp.read_text(encoding="utf-8")
                    if hashlib.sha256(raw.encode("utf-8")).hexdigest() != s.get("page_sha256"):
                        errs.append(f"{sid_}: page_sha256 mismatch")
                    if ex not in collapse(raw):
                        errs.append(f"{sid_}: excerpt not found in raw text")
                    raw_checked += 1
        total += len(sources)
        status = "OK" if not errs else "FAIL"
        raw_note = f", raw-verified {raw_checked}" if raw_present else ", raw not present (skipped)"
        print(f"{sid}: {status} - {len(sources)} sources{raw_note}")
        for e in errs:
            print(f"    - {e}")
        failures.extend(f"{sid}: {e}" for e in errs)
    print(f"TOTAL: {len(files)} scenarios, {total} sources, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
