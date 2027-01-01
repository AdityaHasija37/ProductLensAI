# ProductLens AI 2.0, Phase 1: engine core

**Branch:** `portfolio-v2`. This is continued development, separate from the evaluated academic submission
(tag `academic-submission-2026-12-20`; the `productlens/` and `productlens_web/` packages are unchanged).

**Scope:** the research engine, built standard-library only and offline. It makes no paid calls and no network
calls, and adds no dependencies. A fixture provider replays a synthetic topic: every domain, page and number in
`engine/fixtures/checkout-fixture.json` is invented. The live Claude provider is Phase 2 and needs Aditya's
approval of spending first.

## What it does

`plan → (PM approves) → discover → read → synthesize → semantic check → experiments → assemble → (reviewer finalizes)`

- **Discover:** search results are checked against the blocklist (Baymard is on it) and host rules, and
  de-duplicated by normalised URL.
- **Read:** each page must pass `robots.txt` before it is fetched. Quotes are extracted, and each one must be
  found word for word in the page text. Only quotes of 300 characters or fewer, the page hash and the check
  results are stored, never full page text.
- **Synthesize:** the model proposes findings with one of four kinds. Code de-duplicates them and assigns ids.
- **Semantic check:** must match a strict schema, or the run fails closed. Code decides the final label:
  verified, interpretation, hypothesis or unknown.
- **Experiments:** checked by code for a measurable threshold, a decision rule that uses the threshold, and
  guardrails that differ from the primary metric.
- **Brief:**
  - one JSON document, with a sha256 of its canonical form;
  - Markdown and HTML (with print CSS) rendered from one document tree;
  - includes sources with freshness, source type and caveats, and lists what was left out and why.
- **Finalize:** a named reviewer must acknowledge every open issue by id, with a note. Partial briefs can't be
  finalized. `verify` recomputes the hash and re-renders both exports.
- **Runs:** every step is persisted and resumable, with a heartbeat. Budgets apply per run, per user per day,
  and site-wide per day.

## Audit items and their tests (`tests_v2/test_engine.py`)

| Audit item | Fix | Tests |
|---|---|---|
| R1 label injection | Labels come only from a structured field; control characters rejected; Markdown and HTML escaped; only http(s) links | `TestR1Escaping` |
| R2 malformed check | Strict schema; unknown or duplicate refs fail; no verdict means not verified | `TestR2SemanticCheckFailsClosed` |
| R3 hash coverage | sha256 of the whole canonical brief; `verify` catches edited exports | `TestR3Integrity` |
| R4 resume | Persisted steps; a crash after any step resumes to the identical brief without repeating paid calls; stale heartbeat becomes interrupted | `TestR4Resume` |
| R5 prompt pins | Every prompt is checked against `PINNED.json` before the run's first call | `TestR5PromptPinning` |
| R6 cost control | Reserve before and charge after every paid action; run, user and site caps; overrun gives a labelled partial brief | `TestR6Budget` |
| R9 review | Every issue acknowledged by id, with a note and the reviewer recorded | `TestR9Finalize` |
| R10 experiments | Threshold, decision-rule and guardrail checks | `TestR10Experiments` |
| S3 export parity | One document tree, two serialisations | `TestS3ExportParity` |
| S4 duplicates | Near-duplicate findings merged and listed | `TestPipeline.test_S4_…` |
| Source permissions | Blocklist, robots.txt, no local or IP hosts | `TestPolicy` |

## Run it

```bash
python3 -m unittest discover -s tests_v2 -t . -v
python3 -m engine dry-run            # writes out_v2/runs/<id>/export/brief.{json,md,html}
python3 -m engine verify out_v2/runs/<id>/export
```

## Not in this phase

- Live research: Phase 2, after spending approval.
- The web app and demo mode: Phase 3.
- Accounts and Postgres storage: Phase 4. `FileStore` and `Ledger` are the interfaces Postgres will implement.
- PDF export: Phase 3 uses the browser's print to PDF with the print CSS.
- The source-type rules classify only government or academic and forum hosts. Everything else is shown as
  "not classified" until domains are reviewed, rather than guessed.
