# Audit note: ProductLens AI

Aditya Hasija · packet document 9 of 10 · links: [plan](plan.md), [pre-mortem](pre-mortem.md), [evaluation results](../evidence/evaluation-results-2026-12-20.md), [failure cases](../eval/FAILURE-CASES.md)

The rubric asks for four things here: predictions written before the critique; a reviewer's findings, each judged genuine or false positive by Aditya; the failed cases; and a Gap Account of what a reviewer of that kind could never reach.

**Order kept:**
1. Aditya writes section 1, and it is committed.
2. Only then is the reviewer launched, without being shown section 1.
3. Aditya judges each finding in section 3.
4. Aditya writes the Gap Account in section 5.

## 1. Predictions before critique (Aditya, written before the reviewer runs)

*Aditya's own words, typed in chat on 2026-12-20 before the reviewer was launched, copied word for word.*

**Prediction 1 — Safety and permission controls | High confidence**

I expect the reviewer to find that the core permission boundaries, approval gates and budget controls are implemented properly. We spent considerable time defining these controls before development and tested them extensively. However, passing the tests does not guarantee that every possible edge case is covered.

**Prediction 2 — Experiment quality and evaluator reliability | High confidence**

I expect the reviewer to identify weaknesses in experiment actionability and evaluator consistency. The evaluation showed that experiments can pass structural checks while still lacking sufficient methodological detail. The evaluator also introduced new critical findings after revisions, causing some runs to stop as partial.

**Prediction 3 — Evidence and evaluation limitations | High confidence**

I expect the reviewer to question whether the evaluation provides enough evidence to justify the additional complexity of ProductLens. The unsupported-claim reduction is based on very small counts, the held-out evaluation shows no reduction, and the sample size is limited. Having one primary grader who also developed the product introduces potential bias.

**Prediction 4 — Meaningful human oversight | Medium confidence**

I expect the reviewer to distinguish between technically valid approval mechanisms and meaningful human review. The system records approvals and binds them to specific content, but it cannot establish how thoroughly a person reviewed that content before approving it.

**Prediction 5 — Documentation and reproducibility | Medium confidence**

I expect the reviewer to find that the project is generally well documented and reproducible, given the frozen corpus, checksums, preserved evidence and extensive tests. However, there may still be inconsistencies between documents, incomplete academic deliverables or claims that need more precise qualification.

*Committed before the reviewer was launched; the commit hash is recorded in section 2.*

## 2. The reviewer

*Filled in by Claude Code.*
- **Who or what reviewed:** a fresh Claude subagent, the general-purpose agent type in Claude Code. It shares the model family of the assistant that built the system (Claude) and of the system's own model (Haiku). It is not an independent human or vendor; see the Gap Account.
- **What it was given:**
  - a fresh clone of the GitHub repository, reset to b67580f, the commit just before Aditya's predictions;
  - the commit holding the predictions (f0faab0), which was removed from the clone's history;
  - the assignment rubric text;
  - a brief asking for genuine, located findings across implementation, evaluation, evidence, documentation, human oversight, rubric compliance and honesty.
- **What it was not given:**
  - Aditya's predictions;
  - Claude Code's own conclusions;
  - any memory or notes;
  - the untracked raw source pages (`corpus_raw/`);
  - the local `runs/` folder.
- **What it could inspect or run:**
  - It could read all the code and documents, run the offline tests, the mutation check and mock runs, and write throwaway probe scripts.
  - It could make no live model calls and no network requests.
  - Data boundary: it could not display grade rows or the operator and reason fields of approvals; it could use aggregates only.
- **When:** launched 2026-12-20, after the predictions were committed at f0faab0.
- **Raw report:** `evidence/audit/reviewer-report.md`, saved verbatim.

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
