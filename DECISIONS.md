# Decision log: ProductLens AI final project

Each row says who decided, how, and when. "Chose from options" means Claude Code wrote the options and Aditya picked one.

| Date | Decision | Who | How |
|---|---|---|---|
| 2026-12-07 | Narrow from the Nov PRD to a command-line tool, Python, mock model by default, two gates, A vs C | Proposed by Claude Code; Aditya said "Yes, set them up" to the outlines | Chat |
| 2026-12-14 | Gate docs filled by interview: Aditya's typed answers go into the docs word for word | Aditya | Chose from options |
| 2026-12-14 | Live model for the evaluation: Claude Code CLI (`claude -p`), not an API key; mock stays the default | Aditya | Chose from options |
| 2026-12-14 | Corpus stored as URL + title + access date + short excerpts, not full articles | Aditya | Chose from options |
| 2026-12-14 | Stranger run: a friend | Aditya | Chose from options |
| 2026-12-14 | Build in the personal repo `AdityaHasija37/ProductLensAI` first; copy to the course folder only at submission | Aditya | Chat: "build the project in the given github link first before we do any submission" |
| 2026-12-14 | Brief §4 and §9 reworded (who checks meaning; pitch dates corrected) | Aditya | Own rewrite after Claude Code's challenge |
| 2026-12-14 | Data boundary and action surface answered (round 2); keep the five proposed tools | Aditya | Own answers; tools chosen from Claude Code's proposal |
| 2026-12-15 | Plan, budgets, stops, refusals and replanning triggers (round 3) | Aditya | Own answers; budget numbers accepted from Claude Code's suggestions |
| 2026-12-15 | Dev/held-out split frozen: held out S04, S06, S09, S10 (`eval/split.json`) | Aditya | Own choice |
| 2026-12-15 | A vs C, one live run each; F1–F8 kept, **F9 added by Aditya** (real quote and number, meaning misrepresented); 4 clean drafts | Aditya | F9 and thresholds are his own additions |
| 2026-12-15 | Gates 1 and 2, 24 h expiry, extra confirmations for live mode, resume, budget change | Aditya | Own answers |
| 2026-12-17 | Pre-mortem: F9 is the primary controlled failure, F3 secondary (prediction dated Dec 15) | Aditya | Own choice (F9 is his addition) |
| 2026-12-17 | Contract: must do, must refuse, done, wrong version, may/may not claim, tests T01–T50 | Aditya | Own answers |
| 2026-12-17 | Useful-findings guard: C keeps ≥80% of A's useful supported claims; ≥80% reference-fact coverage | Aditya | Own numbers |
| 2026-12-17 | Live model: Haiku-class first, Sonnet-class only if schema fails in development; fixed before held-out runs | Aditya | Own choice |
| 2026-12-17 | Blind grading with random IDs; scores saved before unblinding | Aditya | Accepted Claude Code's suggestion, own conditions added |
| 2026-12-17 | Gate signed (six documents + CONTRACT T01–T50) | Aditya | Typed sign-off in chat |
| 2026-12-19 | Corpus decisions: verify terms and replace where quotation is prohibited or unclear; keep S08's 40%/55% with different-population caveat; keep S05-F1, S08-U1 as indirect evidence; S03-M1 → original Stanford study or secondary-citation label; disclose vendor/commissioned bias in S02; find an accessible WCAG alternative for S04; review reference facts before freezing | Aditya | Own decisions (chat) |
| 2026-12-19 | Caveats implemented as a `caveat` field that agents, evaluator, baseline, Gate 1 and exports all see; same caveat rule added to the agent and baseline prompts; evaluator gets a `caveat_ignored` issue kind. Prompts changed before any live evaluation run | Claude Code | Implementation of Aditya's decisions; 3 new tests |
| 2026-12-19 | Owner instruction: flag any source that cannot be verified or has unclear permission rather than keeping it silently; judge per scenario whether the evidence supports meaningful findings and experiments; no change to thresholds, held-out split or signed contract without explicit approval | Aditya | Own instruction (chat) |
| 2026-12-19 | Terms checked for every non-federal publisher. Removed as PROHIBITED: Baymard (S01-B1–B4, S08-B1–B3, S10-B1), Microsoft (S02-M1), FIDO Alliance (S02-F1), IIE (S05-I1), NAFSA (S05-N1). Removed as UNCLEAR: Google blog (S02-G1), Champions 12.3 (S06-C1), ITU (S07-I1), Spiegel/Northwestern (S10-S1), HEPI (S03-H1). In all 18 removed. S03-M1 removed as a secondary citation and replaced by the two original arXiv studies (S03-R1, S03-R2). 19 sources added (43 → 44 in total), all CC BY / OGL / Pew / NN/g-permitted or US federal. Each removal, clause and replacement is in `corpus/REMOVED-SOURCES.md` | Claude Code (two subagents), applying Aditya's rule "replace where quotation is prohibited or permission unclear" | Terms pages fetched as text; clauses quoted exactly; no paywall, login or bot challenge bypassed |
| 2026-12-19 | Consequence: Aditya's S08 ruling (keep 40% and 55% with different-population caveat) and the S02-M1/G1/F1 bias disclosures no longer apply, because those sources are gone. The same disclosure was applied to their replacements: S02-D1, S02-W1, S02-W2 carry vendor/commercial-bias caveats | Claude Code | Follows from the removals; for Aditya's review |
| 2026-12-19 | Caveats added to 25 sources: the owner-specified ones that still apply (S05-F1 general US adults; S08-U1 all e-commerce, not grocery; vendor bias on S02 replacements) plus scope caveats on new and existing sources (population, domain, date, vendor) | Claude Code | Applying Aditya's caveat rule; verifier, 56 tests and mock suite re-run |
| 2026-12-19 | Reference facts rewritten so each fact states only what its stored excerpt says ("page context" removed, because a brief can only cite stored excerpts); facts whose source was removed are listed as dropped, not silently replaced | Claude Code | Draft for Aditya's approval before freeze |
| 2026-12-19 | Pre-mortem F9 example used a hypothetical "35%" checkout figure; the live plant now uses S01-E1's real "12%". The prediction and mechanism are unchanged (real quote, real number, wrong meaning; passes quote and number checks). F3 plant uses "35%", absent from the quote | Claude Code | Checked: F9 passes code checks, F3 downgraded `number_not_in_quote:35%`. `packet/pre-mortem.md` not edited |
