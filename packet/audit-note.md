# Audit note: ProductLens AI

Aditya Hasija · packet document 9 of 10 · links: [plan](plan.md), [pre-mortem](pre-mortem.md), [evaluation results](../evidence/evaluation-results-2026-12-20.md), [failure cases](../eval/FAILURE-CASES.md)

The rubric asks for four things here: predictions written before the critique; a reviewer's findings, each judged genuine or false positive by Aditya; the failed cases; and a Gap Account of what a reviewer of that kind could never reach.

**Order kept:**
1. Aditya writes section 1, and it is committed.
2. Only then is the reviewer launched, without being shown section 1.
3. Aditya judges each finding in section 3.
4. Aditya writes the Gap Account in section 5.

## 1. Predictions before critique (Aditya, written before the reviewer runs)

*Aditya's own words. Write what you expect an independent reviewer to find, and where. For each, say how confident you are (high / medium / low).*

1.
2.
3.
4.
5.

*Committed at: (commit hash added when committed)*

## 2. The reviewer

*Filled in by Claude Code when the review runs.*
- Who or what reviewed:
- What it was given (and not given):
- What it could inspect or run:
- When:
- Raw report: `evidence/audit/reviewer-report.md`

## 3. Findings and Aditya's judgements

*Each finding is listed as the reviewer wrote it. Aditya marks each one **genuine** or **false positive**, gives one line of reasoning, and says what was done about it (fixed, recorded as a limitation, or no action).*

| # | Finding (reviewer) | Genuine / false positive (Aditya) | Reason (Aditya) | Action |
|---|---|---|---|---|

## 4. Predictions against findings

*Which predictions were confirmed, which were missed, and which findings were not predicted. Claude Code drafts the comparison; Aditya checks it.*

## 5. Gap Account (Aditya)

*What a reviewer of this kind could never reach, however careful, and why. Aditya's own words.*

## 6. Failed cases

- **Five held-out failure cases from blind grading**, with root causes: [`eval/FAILURE-CASES.md`](../eval/FAILURE-CASES.md). Three came from A and two from C. The code checks caught none of them. C's evaluator flagged FC3, and FC2 happened because C never read one approved source.
- **System-level failures:**
  - 3 of 10 C runs stopped `partial`, each after its one revision;
  - 5 accurate claims were wrongly downgraded because of a year or document number;
  - claim ids were reused across sections in 4 of 10 C runs.
- **Threshold failures:**
  - actionability: C 3.5 against a bar of 4.0;
  - per-scenario fact coverage: 6 of 10 scenarios;
  - held-out unsupported-claim reduction: 0%.

  See [evaluation results](../evidence/evaluation-results-2026-12-20.md).
