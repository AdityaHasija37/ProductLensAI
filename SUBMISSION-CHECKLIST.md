# Submission checklist (INFO 7375 final project, due 2026-12-20, 11:59 pm ET)

Kept by Claude Code from the Canvas rubric Aditya pasted at the start of the project. Updated 2026-12-20 UTC (evening of 2026-12-19 ET), after the held-out A vs C runs. "Aditya" means the item must be his own work or decision.

## Built system (rubric: loop, tools, state, stop condition, human gate)

- [x] Loop with exits and a budget: `productlens/loop.py`, `budget.py`
- [x] Tools with a permission policy enforced in code: `policy.py`
- [x] State that survives a restart: `state.py`
- [x] Stop condition that is not "the model said done": `Run.success_problems`
- [x] Human gates bound to what was seen (sha256): `gates.py`
- [x] Contract tests T01–T50 plus 17 more (67 in all), and the mutation check (12/12)

## Evaluation (in Aditya's agreed order)

- [x] Corpus and reference facts approved and frozen (`corpus/FREEZE.json`, tag `corpus-freeze-2026-12-19` → 2771a2d)
- [x] Live F9 controlled failure: `evidence/live-f9-2026-12-20.md`
- [x] Live F3 controlled failure: `evidence/live-f3-2026-12-20.md`; combined in `evidence/controlled-failures.md`
- [x] Live planted-failure suite (F1–F9 plus clean controls), run by Aditya: code 24/36, evaluator 36/36 (checked by wording), 0/4 false alarms for each; `evidence/live-suite-2026-12-20.md`
- [x] Development A vs C (S01, S02, S03, S05, S07, S08), run by Aditya: 12/12 runs recorded (1 C run `partial` by the stop rule), $0.1505, no blocking problem; `evidence/ab-development-2026-12-20.md`. **Do not open the raw A vs C files before blind grading**
- [x] Prompts and configuration frozen before the held-out runs: `eval/PROMPT-CONFIG-FREEZE.json` and `.sha256` (25 files; tag `prompts-config-freeze-2026-12-20`). Check with `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256` before running
- [x] Held-out A vs C (S04, S06, S09, S10), run by Aditya after verifying the freezes: 8/8 runs recorded (2 C `partial` by the stop rule), $0.0969, within budget; `evidence/ab-held-out-2026-12-20.md`. **Do not open the raw A vs C files before blind grading**
- [ ] Blind grading. The packet was prepared on 2026-12-20: 20 briefs in `eval/blind/`, guide `eval/GRADING-GUIDE.md`, key hash in `evidence/blind-packet-2026-12-20.md`.
  - [ ] Aditya grades all 20 rows of `eval/blind/grades.csv` (no blanks; nothing excluded).
  - [ ] Aditya records at least 5 held-out failure cases in `eval/FAILURE-CASES.md`.
  - [ ] Claude Code commits the completed grades **before** unblinding.
  - [ ] Aditya runs `python3 -m productlens.evaluation score`; Claude Code commits the key (checked against its hash) and fills in the after-unblinding fields from the logs.
- [ ] Results against the thresholds in `packet/plan.md` §10, unchanged, reported honestly

## Review (Aditya's judgement required)

- [ ] **Independent audit:**
  - [ ] Aditya writes his predictions *before* the audit.
  - [ ] A reviewer subagent audits the system.
  - [ ] Aditya judges each finding: genuine or false positive.
- [ ] **Gap Account:** what the audit found against what Aditya predicted, in his words
- [ ] **Stranger run:** Aditya's friend runs it from the README alone; record what happened (`STRANGER-RUN.md`)
- [ ] **Final sign-off and decision:** ship, narrow, defer or stop, in Aditya's words

## Packet documents (10)

- [x] `packet/brief.md` (Aditya)
- [x] `packet/data-boundary.md` (Aditya)
- [x] `packet/action-surface-map.md` (Aditya)
- [x] `packet/plan.md` (Aditya)
- [x] `packet/gates.md` (Aditya)
- [x] `packet/pre-mortem.md` (Aditya)
- [ ] `packet/evidence.md`: Claude Code drafts from the results, Aditya checks
- [ ] `packet/artifact.md`: Claude Code drafts, Aditya checks
- [ ] `packet/audit-note.md`: after the audit; Aditya's judgements
- [ ] `packet/transfer-reflection.md`: **Aditya's own words**

## Repository documents

- [x] `CONTRACT.md` with Aditya's signed gate (a484362)
- [x] `DECISIONS.md` (who decided what), kept current
- [x] `SOURCES.md`: corpus credits and licences
  - [ ] "Other references" section: **Aditya**
- [ ] `FRICTIONAL.md` entries: **Aditya's own words**. The 2026-12-07 entry is still empty, and the build friction since then is not yet written up.
- [x] `README.md`: what was built, how to run it, what ran, limitations; kept current

## Demo and submission

- [ ] Demo, 5 minutes or less, in Aditya's own voice. The MP4 stays out of git; record its SHA-256.
- [ ] Copy into the course repo `fall-2026/aditya-h/final-project/` at submission (files, not history)
- [ ] Zip named `Hasija_Aditya_INFO7375_FinalProject.zip`
- [ ] Canvas gets: GitHub folder link, final commit hash, MP4 SHA-256
- [ ] After submission: delete `corpus_raw/` (data-boundary exception), and optionally ask GitHub Support to purge the old pre-rewrite commits

## Final explanation document (plain language, for Aditya)

- [ ] Write it, covering:
  - the project's evolution and the 4 interview rounds;
  - decisions and their reasons;
  - architecture;
  - the corpus review and licensing;
  - the source-permission mistake and the history remediation;
  - the number-check fix (50 → 67 tests) and the mutation-testing correction;
  - the controlled failures;
  - evaluation results;
  - limitations: UX, Ctrl+C, id collisions, percentage points, evaluator variability, thin evidence;
  - the roadmap;
  - how to present the project in PM interviews.
