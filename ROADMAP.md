# Post-submission roadmap

The implementation that was evaluated is frozen: tag `prompts-config-freeze-2026-12-20`, plus the corpus freeze. Fixing these defects before submission would mean the submitted results no longer describe the submitted code.

So Aditya decided (2026-12-20): "Do not change the frozen implementation, prompts, corpus, grades or thresholds. Make necessary documentation corrections transparently and add the implementation defects to a post-submission roadmap."

None of the fixes below has been written or tested. Each needs a contract test first, then a fresh evaluation on new held-out scenarios before any result is claimed.

## From the independent audit (2026-12-20)

Each item gives the finding number from [evidence/audit/reviewer-report.md](evidence/audit/reviewer-report.md).

| # | Defect | Finding | Proposed fix | Test to add first |
|---|---|---|---|---|
| R1 | A claim text containing a line break can show a fake "[supported]" line at Gate 2 and in `brief.md`. Shown with the mock model; never seen live. | 2 | Reject or escape control characters in every model-supplied string during the schema check, before anything is rendered. | A claim with an embedded line and fake label is rejected, or rendered on one line. |
| R2 | An evaluator issue with an off-schema severity ("Critical", "blocker", a plain string) is dropped silently and the run passes. | 3 | Treat any malformed issue, or a verdict of "issues" with no valid issue, as `evaluator_failed` (critical). Log the raw evaluator output. | Extend T44 to off-schema severities and shapes. |
| R3 | The Gate 2 hash covers only the screen text. Exported sources, excerpts and caveats are not covered, caveats are not shown at Gate 2, and `verify` compares the export with itself. | 4 | Show sources and caveats at Gate 2. Hash a canonical serialisation of everything exported. Make `verify` compare against the stored gate record. | Editing any exported field after Gate 2 voids the approval, and `verify` fails. |
| R4 | Malformed model output (wrong types) crashes a run into a stuck `running` state. A brief with zero supported claims counts as success. The approved source set is not refreshed on re-approval. | 12 | Type-check claim fields. Catch unexpected exceptions into a recorded `failed` state. Require at least one supported claim, or an explicit "insufficient evidence", for success. Refresh the approved set on re-approval. | One test per probe the reviewer ran. |
| R5 | Prompt hashes are recorded at the start and never re-checked. | 13 | Show prompt hashes at Gate 1 and re-check them before every model call. | Editing a prompt mid-run stops the run. |
| R6 | The $15 evaluation ledger is not used by `productlens run` live runs. | 14 | Pass the ledger in live CLI runs, or keep it harness-only and say so in the CLI's confirmation text. | A live CLI run adds to the ledger. |
| R7 | `evaluation suite` and `evaluation blind` overwrite committed evidence. | 15 | Refuse to overwrite existing grades or key without `--force`, and write mock output to a separate path. A README warning was added on 2026-12-20. | `blind` refuses when `grades.csv` has scores. |
| R8 | Batch Gate 1 approval: each run's hash is computed by code, and one live confirmation is reused for every resume. | 5, 18 | Have the operator quote each plan's hash, or a hash of the batch file that code verifies. Confirm the remaining budget at each resume, as `packet/gates.md` §15 describes. | A batch approval with a wrong batch hash is refused. |
| R9 | Approvals record a valid decision but not review depth. | 5 | Require Gate 2 acknowledgement of each open issue by id. Consider a minimum review time, and show the time taken in the record. | Gate 2 with an unacknowledged open issue is refused. |
| R10 | F7's code check passes any threshold containing a digit. The experiment schema checks only that fields exist. | 8, and the actionability results | Stricter experiment schema: metric numerator and denominator, baseline or measurement plan, cohort, duration, named guardrail. | Vague experiments are rejected. |
| R11 | Agents may leave approved sources unread, and Gate 1 cannot narrow the source set. | 11 | Report unread approved sources at Gate 2, let the operator deselect sources at Gate 1, and test a "read all approved sources" option against coverage. | An unread source appears in the Gate 2 text. |

## Web interface (added 2026-12-20, after the evaluation)
Added as a presentation layer over the frozen backend ([evidence/web-interface-2026-12-20.md](evidence/web-interface-2026-12-20.md)). Not yet done:
- **W1 Custom intake.** Let a PM enter their own product, feature and objective, with a source-approval and licence step before Gate 1. Today the 10 reviewed scenarios fix all three.
- **W2 Real accountability at the gates.** Sign-in, so the recorded operator is an authenticated person rather than a typed name.
- **W3 Public demo hardening.** The per-visitor limit now reads `CF-Connecting-IP`, confirmed on the live site on 2026-12-20. Still to do: clean-up of old runs, so the 300-run cap cannot lock the demo until it restarts; unguessable run links; and a limit that does not group everyone behind one shared address.
- **W4 Evaluate the interface itself.** A stranger run and a usability test on the web journey, an accessibility audit, and a check that live runs behave as in the CLI.
- **Live mode publicly:** Aditya decided not to expose live execution publicly "until the relevant audit vulnerabilities have been addressed". Which ones count is his call; Claude Code's suggestion is R1–R4 and R8.

## Evaluation work, if the project continues
- **Held-out plants:** paraphrased, model-generated planted errors on held-out scenarios, with an evaluator prompt that does not name them (finding 8).
- **A second grader:** a grader who did not build the system, with briefs normalised in length and id style to reduce separability. Record a note for every unsupported judgement (finding 6).
- **Both metrics:** report unsupported claims as counts and as rates, with the denominator defined before grading (finding 7).
- **Larger sample:** more scenarios and repeated runs, so differences can be tested (finding 18).

## Known limitations recorded during the build (not fixed)
- "Percentage points" is read as "%" by the number check.
- No progress output during model calls. Ctrl+C is not caught, leaving runs marked `running`.
- Claim ids collide across sections.
- Years and document numbers are read as statistics: 5 accurate C claims were downgraded.
- Evaluator variability between passes.
