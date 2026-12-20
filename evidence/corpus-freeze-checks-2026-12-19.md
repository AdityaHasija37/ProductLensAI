# Pre-freeze checks (run by Claude Code, 2026-12-19)

**Frozen files are unchanged.** Last commit touching each:
- `eval/split.json`: bc8232c (2026-12-15)
- `packet/plan.md` (thresholds) and `packet/pre-mortem.md`: b18f001 (2026-12-17)
- `CONTRACT.md`: a484362 (2026-12-17, Aditya's sign-off)

None has uncommitted changes.

**Caveats reach both A and C** (one-off check; a temporary caveat was set in memory on one S01 source and never saved):

| Check | Result |
|---|---|
| A: baseline task carries the caveat | True |
| A: baseline prompt has the caveat rule | True |
| C: agent prompt has the caveat rule | True |
| C: `read_source` returns the caveat | tested in `tests/test_caveats.py` |
| Evaluator prompt flags `caveat_ignored` | True |

**Mutation check after the caveat change:** 10/10 wrong versions still caught.

## Terms review and source replacement (2026-12-19, later the same day)

Run by Claude Code and two subagents, applying Aditya's rule: "replace where quotation is prohibited or permission unclear". Nothing here was checked by Aditya yet.

- **Terms:** every non-federal publisher's terms page was fetched as text and the deciding clause quoted. 18 sources were removed (PROHIBITED: Baymard, Microsoft, FIDO Alliance, IIE, NAFSA; UNCLEAR: Google blog, Champions 12.3, ITU, Spiegel/Northwestern, HEPI; S03-M1 removed as a secondary citation). 19 were added. The corpus went from 43 to 44 sources. Details are in `corpus/REMOVED-SOURCES.md`.
- **Verifier:** `python3 corpus/verify_corpus.py` passed: 10 scenarios, 44 sources, 0 failures, all raw-verified.
- **Excerpt length:** every excerpt is 25 words or fewer (longest 25).
- **Caveats:** 25 sources carry one. Owner-specified caveats were kept where the source survived (S05-F1, S08-U1). The S02 vendor-bias disclosure moved to the replacement sources.
- **Tests:** 56 run, OK. **Mutation check:** 10/10 caught.
- **Mock suite** (offline, mock model): code catches F1–F4, F7 and F8 at 4/4. F5, F6 and F9 are caught at 0/4, which is expected because they are evaluator-only. Clean drafts gave 0 false alarms, the same as before the corpus change.
- **Planted claims on S01:** F9 now uses S01-E1's "12%" and passes the code checks ('supported', no flags), as the pre-mortem predicts. F3 uses "35%" and is downgraded with `number_not_in_quote:35%`.
- **Frozen files** (`eval/split.json`, `packet/*`, `CONTRACT.md`) have no changes.
- **Found:** the number check reads digits only. S05-F1 and S09-F1 state their figures in words, so a correct claim citing them as "63%" or "14%" would be downgraded. This is not fixed; it is open decision 2 in `corpus/CORPUS-REVIEW.md`.
