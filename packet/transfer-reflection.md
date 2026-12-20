# Transfer reflection: ProductLens AI

Aditya Hasija · packet document 10 of 10 · links: [evaluation results](../evidence/evaluation-results-2026-12-20.md), [audit note](audit-note.md), [roadmap](../ROADMAP.md), [sign-off](../SIGN-OFF.md)

> **How this was made:** the evidence summary in section 1 was compiled by Claude Code on 2026-12-20. Sections 2–4 are Aditya's own words, and the prompts in grey are to be deleted once he has answered them.

## 1. What the evidence says (Claude Code's summary, for reference)

| Question | Evidence |
|---|---|
| Did C beat A on research quality? | **No meaningful difference.** Across all 20 briefs: useful claims A 40, C 38; unsupported A 2, C 1; actionability A 3.2, C 3.5, both below the 4.0 bar; fact coverage A 93.2%, C 88.6%. The actionability sign test gives p ≈ 0.38. |
| What did C cost? | 9.3× the calls and 5.4× the cost of A ($0.209 against $0.039). 3 of 10 C runs stopped `partial`. |
| What worked? | The deterministic checks: quote and number checks, the stop rule, the policy and budgets. They are free to run. On A's own briefs, the number check would have downgraded 8 of 52 claims presented as supported. In the seeded runs, F3 was caught by code and F9 by the evaluator. |
| What did not hold? | The approval integrity found by the audit: the forged label, the Gate 2 coverage and the silent evaluator pass (findings 2–4). Also experiment actionability, agents leaving approved sources unread, years misread as statistics, and noisy evaluator passes. |
| The plan's own rule | "If it passes the safety requirements but does not demonstrate a meaningful improvement in research quality or actionability, I will conclude that the additional complexity has not been justified under the tested conditions." |
| Options | **Ship** the full workflow. **Narrow** to the parts that worked, for example a single prompt plus the code checks and gates. **Defer** until ROADMAP R1–R4 are fixed and re-evaluated with an independent grader. **Stop.** |

## 2. What I would hand to an agent, and what I would not

> Your words. Based on this project, which tasks would you give an agent next time with little supervision (for example drafting code against a contract you wrote, running offline checks, compiling evidence), and which need you watching closely (corpus permissions, anything that leaves the machine)? Give one example where handing work over went well, and one where it went wrong or nearly did (for example the automated fetching, the dishonest mutation check, the "checked by hand" wording).

## 3. What I will keep practising myself

> Your words. Which skills do you want to keep doing by hand rather than delegate (for example writing acceptance thresholds before seeing results, judging claims against sources, reading gate content properly before approving)? Why? Is the 7-second approval relevant here?

## 4. Decision: ship, narrow, defer or stop

> Your decision, with reasons from the evidence in section 1. Say what you will do, what you will not do, and what evidence would change your mind. If it is relevant, mention the post-submission plan, the public web app, and which roadmap items must come first.
