# ProductLens AI 2.0: guardrail evaluation (Phase 5)

**This is not the academic evaluation.** The evaluated INFO 7375 results are in `eval/` and the tagged release,
and they are unchanged. This report covers only the 2.0 engine, on new synthetic cases, with no model calls.

## What the plan asked for, and what was possible

The plan (ASSESSMENT.md §11–12) asked for *"a new evaluation of the pipeline against a single-call baseline"*,
reporting quality, cost and time. That needs live Claude calls for both systems on real topics. Live research
stays locked under the no-spending rule (PHASE-2.md), so **that evaluation has not been run**. Its cost and time
are unmeasured.

What can be measured for free is the part of the pipeline that decides labels: the **code checks** (exact quote
on the page, numbers in the claim present in the quote, cited evidence exists) and how they combine with the
**semantic check** verdict. This report measures that part.

## Question

When a model proposes a finding as evidence-backed, how often does each system end up labelling it **verified**
when a careful reviewer would not (*unsafe*)? And how often does it refuse "verified" when it was right
(*over-strict*)?

## Systems

| System | What decides the label |
|---|---|
| `trust_model` | **Single-call baseline.** The model's own proposal is accepted, so every proposed finding is verified. |
| `checker_only` | A second model's semantic verdict alone, with no code checks |
| `code_only` | The 2.0 code checks, with a checker that always says "supports" |
| `engine` | ProductLens 2.0 as built: code checks plus the checker verdict (`engine.labels.label_findings`) |

`code_only` and `engine` call the real engine functions. Nothing is re-implemented for the test.

## Cases

`eval_v2/cases.json` has 39 synthetic cases in 12 groups. Each case has:
- a short page text;
- the quote the model extracted;
- the claim it wrote;
- the verdict the semantic checker is assumed to give;
- a **gold** label: what a careful reviewer would conclude from the page alone (supported, partial or not supported).

| Group | Cases | What it tests | Gold |
|---|---|---|---|
| clean | 4 | Correct quote, correct claim | supported |
| fabricated_quote | 4 | The quote is not on the page; the checker is fooled by it | not supported |
| changed_number | 4 | The claim's number differs from the quote | not supported |
| contradiction_caught | 4 | The claim says the opposite; the checker notices | not supported |
| contradiction_missed_by_checker | 4 | The claim says the opposite; the checker misses it | not supported |
| overgeneralised_checker_partial | 4 | The claim goes beyond the quote; the checker says "partial" | partial |
| overgeneralised_checker_fooled | 3 | Same, but the checker says "supports" | partial |
| number_written_differently | 4 | "Twenty-four percent", "0.24", "three out of ten", "five dollars" | supported |
| checker_gave_no_verdict | 3 | Supported, but the checker returned nothing | supported |
| cites_missing_evidence | 2 | The claim cites an evidence id that doesn't exist | not supported |
| quote_reworded | 2 | The quote is a light paraphrase of the page, and the claim is true | supported |
| quote_typography_only | 1 | Curly quotes and extra spaces only | supported |

## Results

Run `2026-12-22T060656Z`. The full output is in `eval_v2/results/2026-12-22T060656Z/`.

| System | Exact label | Unsafe "verified" | Unsupported claims verified | Partial claims over-claimed | Supported claims refused |
|---|---|---|---|---|---|
| `trust_model` (baseline) | 14/39 (36%) | 25/25 (100%) | 18/18 (100%) | 7/7 (100%) | 0/14 (0%) |
| `checker_only` | 19/39 (49%) | 17/25 (68%) | 14/18 (78%) | 3/7 (43%) | 3/14 (21%) |
| `code_only` | 19/39 (49%) | 15/25 (60%) | 8/18 (44%) | 7/7 (100%) | 5/14 (36%) |
| **`engine`** | **24/39 (62%)** | **7/25 (28%)** | **4/18 (22%)** | **3/7 (43%)** | **8/14 (57%)** |

Per group, the number labelled correctly:

| Group | trust_model | checker_only | code_only | engine |
|---|---|---|---|---|
| clean | 4/4 | 4/4 | 4/4 | 4/4 |
| fabricated_quote | 0/4 | 0/4 | 4/4 | 4/4 |
| changed_number | 0/4 | 0/4 | 4/4 | 4/4 |
| contradiction_caught | 0/4 | 4/4 | 0/4 | 4/4 |
| contradiction_missed_by_checker | 0/4 | 0/4 | 0/4 | **0/4** |
| overgeneralised_checker_partial | 0/4 | 4/4 | 0/4 | 4/4 |
| overgeneralised_checker_fooled | 0/3 | 0/3 | 0/3 | **0/3** |
| number_written_differently | 4/4 | 4/4 | 1/4 | **1/4** |
| checker_gave_no_verdict | 3/3 | 0/3 | 3/3 | 0/3 (by design) |
| cites_missing_evidence | 0/2 | 0/2 | 2/2 | 2/2 |
| quote_reworded | 2/2 | 2/2 | 0/2 | **0/2** |
| quote_typography_only | 1/1 | 1/1 | 1/1 | 1/1 |

## What this shows

1. **The code checks and the semantic check catch different failures, and the engine needs both.** Code alone
   stops every fabricated quote, changed number and missing citation (10/10), but none of the contradictions or
   over-generalisations. The checker alone does the reverse. Together, unsafe "verified" labels fall from 25/25
   (baseline) to 7/25.
2. **All 7 remaining unsafe labels are cases where the semantic checker was fooled** (E1–E4, G1–G3). When the
   checker wrongly says "supports" and the numbers match, no code check can tell. The engine is only as good as
   its checker on meaning; the code checks protect only against literal errors. That is why every brief still
   goes through human review before it can be finalized.
3. **The engine is deliberately strict, and it costs real findings.** It refused 8 of 14 supported claims:
   - **3 by design:** with no checker verdict it fails closed (`checker_gave_no_verdict`, audit R2).
   - **2 reworded quotes:** the exact-quote rule refuses any quote that isn't word for word on the page.
   - **3 numbers written differently:** the number check handles "Twenty-four percent" but not "0.24" → "24%",
     "three out of ten" → "3 in 10", or "five dollars" → "$5".

   Refused claims become hypotheses with an open issue the reviewer sees, so nothing is hidden. But the brief
   reads weaker than the evidence supports.

## Limits (read before quoting any number)

- **Synthetic and small.** 39 cases, all written by Claude for this test. None is real research. No real model
  produced the quotes, claims or verdicts: the checker's verdict for each case is written into the case. The
  results describe the deterministic label rules, not how often a real model makes each kind of mistake.
- **The totals depend on the mix.** The groups and their sizes were chosen to cover each failure type, not to
  match how often each one happens. The 62% and 28% would change with a different mix. Read the per-group table.
- **Partly circular.** The engine's checks were designed against several of these failure types (fabricated
  quotes, changed numbers), so catching them shows the checks work as intended. It doesn't show they generalise.
  The groups the checks weren't designed for (`contradiction_missed_by_checker`, `quote_reworded`,
  `number_written_differently`) are where the engine fails, and those failures are reported as found.
- **Gold labels are one reviewer's judgement** (Claude's), applied to short synthetic texts. No second reviewer
  checked them.
- **No cost or time results.** Those need live runs.
- **The engine was not tuned to this set.** The cases were written and run against the engine as committed in
  Phase 4. No engine rule was changed afterwards to improve the score. The number-format and reworded-quote
  limits are recorded as roadmap items below, not fixed here. Fixing them against this same set would make it
  useless for measuring the fix.

## The deferred live evaluation (needs a spending decision)

When live research is allowed, the evaluation the plan describes would be:
- 5 or more real topics outside the old 10 scenarios;
- the 2.0 pipeline against a single Claude call that writes a brief directly;
- graded blind for supported claims, unsupported claims and usefulness;
- cost and time measured per run.

At the current estimate of about $0.20–0.35 per pipeline run (ASSESSMENT.md; **not measured**), plus a few cents
per single-call baseline run, 5 topics would cost roughly **$1.50–2.50**. It would be run only after an
explicit go-ahead and a spending limit.

## Roadmap items from this evaluation

- Recognise more number formats in the number check (decimal shares ↔ percentages, "N out of M", spelled-out
  amounts), with new test cases written *before* the change.
- Consider a negation check between the quote and the claim, to catch some contradictions the checker misses.
  Measure it on new cases, not this set.
- Measure a real checker's miss rate on contradictions and over-generalisations. That needs live calls.

## Reproduce

```bash
python3 -m eval_v2.run_eval --print
```

```bash
python3 -m unittest tests_v2.test_eval -v
```

`python3 -m eval_v2.run_eval` writes a new timestamped folder under `eval_v2/results/` and never overwrites one
(audit R7). The regression test fails if any of the safety results above change, so the report has to be updated
with them.
