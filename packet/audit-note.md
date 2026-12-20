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

The full text of each finding, with the reviewer's probes and suggested fixes, is in the [reviewer report](../evidence/audit/reviewer-report.md). The table gives the reviewer's severity and a one-line summary written by Claude Code.

| # | Severity | Finding (reviewer, summarised) | Genuine / false positive (Aditya) | Reason (Aditya) | Action |
|---|---|---|---|---|---|
| 1 | critical | Required deliverables are missing: three packet documents, audit-note content, STRANGER-RUN, demo, FRICTIONAL, the sign-off and driver's-seat devices, SOURCES contribution section and ChatGPT use, README pitch-change line. | | | |
| 2 | major | Model text containing a newline can forge a "[supported]" line at Gate 2 and in `brief.md` (`gates.brief_text`); shown with the mock model, not seen in any live run (0 of 442 claims contain a newline). | | | |
| 3 | major | Evaluator issues with an off-schema severity (for example "Critical", "blocker", plain strings) are dropped silently and the run passes (`loop.py:384–391`), contrary to T44; raw evaluator output is not logged. | | | |
| 4 | major | The Gate 2 hash does not cover the exported sources, excerpts and caveats; a tampered `state.json` exported with `verify` still reporting a match; caveats are never shown at Gate 2. | | | |
| 5 | major | Approvals were hash-bound but not meaningful reviews: Gate 1 decided in 7–17 s, Gate 2 in 53–85 s for about 2,400 words, batch Gate 1 in about 7 s; short reasons; batch binding is computed by code, so "bound to what was shown" is overstated. | | | |
| 6 | major | Blind grading was weakly blind (brief length separates 19 of 20; id quirks), took at most about 54 minutes, left no notes, and ChatGPT use is not in SOURCES or the data boundary. | | | |
| 7 | major | The plan says unsupported-claim "rate" but the analysis used counts; by rate, held-out is 4.3% → 2.7% (38% reduction, meets the bar) and all 20 briefs give 71%. | | | |
| 8 | major | Planted-failure results are weak evidence: the evaluator prompt names the F9 and F6 patterns, plants are one template, clean drafts drew 12 major issues, F7's code catch only needs a digit, and "checked by hand" was Claude Code. | | | |
| 9 | major | "No implementation code existed when this was signed" cannot be shown from git (code committed 14 minutes after the sign-off); the Dec 15 pre-mortem date is self-reported. | | | |
| 10 | minor | "Met every safety threshold" is partly vacuous: no refusal, budget stop or Gate 2 decision occurred in any A-vs-C live run; those controls rest on offline tests. | | | |
| 11 | minor | C's agents left approved sources unread in 6 of 10 runs, which explains 3 of the 4 coverage shortfalls; Gate 1 cannot narrow the source set. | | | |
| 12 | minor | Malformed model output (wrong types) crashes a run and leaves it stuck in "running"; a brief with zero supported claims counts as success; the approved source set is not refreshed on re-approval. | | | |
| 13 | minor | Prompt hashes are recorded at start and never re-checked; an edited prompt was used mid-run while the record kept the old hash. | | | |
| 14 | minor | The $15 evaluation ledger is not used by `productlens run` live runs; controlled-failure and dev-check spend is not in it. | | | |
| 15 | minor | `evaluation suite` and `evaluation blind`, as listed in README, overwrite committed evidence (including `grades.csv` and the key) without warning. | | | |
| 16 | minor | Documentation inconsistencies: "43 sources", stale README headings, duplicate plan section numbers, open points in the action-surface map, a Claude-added line in Aditya's plan text, "N of 6" labels, an absolute path, the quick start's repo, a stale `.gitignore` line. | | | |
| 17 | minor | The data-boundary inventory omits operator names, `corpus_raw/`, the key, the ledger and ChatGPT, and does not say that `claude -p` may load local context. | | | |
| 18 | note | Statistical notes: sign test p ≈ 0.38 for actionability; 51 of C's 90 supported claims were neither useful nor unsupported; "resolved" criticals cannot be verified; one live confirmation reused across the batch. | | | |

## 4. Predictions against findings

*Which predictions were confirmed, which were missed, and which findings were not predicted. Claude Code drafts the comparison; Aditya checks it. Draft, not yet checked by Aditya.*

| Prediction | Confidence | Findings that bear on it | Outcome (draft) |
|---|---|---|---|
| P1 Safety and permission controls implemented properly; edge cases may remain | High | 2, 3, 4, 10, 12, 13, 14 | **Partly wrong.** The reviewer confirmed the tests, mutation check and freezes pass, and found no refused or unauthorised action. But it found that edge cases reach the gates themselves: a forged "[supported]" line (2), a silently passed evaluator (3) and an export the Gate 2 hash does not cover (4). The prediction expected edge cases, not defects in the approval gate. |
| P2 Weak experiment actionability and evaluator consistency | High | 8, 18 | **Confirmed, and extended.** The reviewer added that the evaluator prompt names the planted patterns, that the plants are one template, and that F7's code check accepts any threshold containing a digit. |
| P3 Evaluation too thin to justify the complexity; one grader who built it | High | 6, 7, 10, 18 | **Confirmed, with one reversal.** Small counts and the single grader were found as predicted; separability and missing notes were added. Finding 7 cuts the other way: by the plan's word "rate", held-out meets the 30% bar. |
| P4 Approvals technically valid but not proof of meaningful review | Medium | 5, 4 | **Confirmed.** The reviewer measured it with decision times and reason lengths. It also found a binding defect (4) that the prediction did not anticipate. |
| P5 Well documented and reproducible, with some inconsistencies and incomplete deliverables | Medium | 1, 9, 15, 16, 17 | **Confirmed.** Reproducibility checks passed from a fresh clone and all 83 links resolved. The incomplete deliverables (1) were rated critical. |

**Findings no prediction covered:** 2 (newline forgery), 3 (off-schema evaluator severity), 4 (Gate 2 hash coverage), 7 (rate against counts), 9 (contract timing not provable from git), 11 (unread approved sources), 13 (prompt hash not re-checked), 14 (ledger not used by live runs), 15 (documented commands overwrite evidence), 17 (data-boundary inventory and ChatGPT).

**Calibration:** the two medium-confidence predictions (P4, P5) were both confirmed. Of the high-confidence ones, P2 and P3 were confirmed and P1 was the least accurate.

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
