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
