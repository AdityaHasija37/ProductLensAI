## Open decisions for Aditya (2026-12-19)

Written by Claude Code. Each item needs Aditya's answer before the freeze. Recommendations are Claude Code's.

1. **Approve the reference facts and freeze the corpus**, or say what to change. The changes since the 12-17 corpus:
   - 18 sources were removed and 19 added; the corpus now has 44 sources.
   - 25 sources gained a caveat.
   - The facts now state only what their excerpts say.
2. **Numbers written as words (S05-F1 "Sixty-three percent", S09-F1 "Fourteen percent").**
   - The number check reads digits only. A correct claim such as "14% used BNPL" that quotes S09-F1 would be downgraded with `number_not_in_quote:14%`. This would happen in both A and C runs.
   - Neither saved page states the figure in digits, so the corpus cannot fix it.
   - Options:
     - (a) A small change so the number check also reads spelled-out percentages, with a regression test, logged in `DECISIONS.md` before any live run. *Recommended.*
     - (b) Leave it and record it as a known limitation.
3. **Author credit.**
   - The NY Fed licence (S09-N1) requires named authors to be credited when the content identifies them. NN/g asks for proper citation with a link.
   - The data boundary (§ identifiers) excludes customer and reviewer names, not the authors of published research.
   - Options:
     - (a) Credit the authors in `SOURCES.md` only. Nothing extra is sent to the model. *Recommended.*
     - (b) Drop S09-N1.
4. **Sources with conditions.**
   - WebAIM (S04-W1) may be reproduced only free of charge, with the © WebAIM credit.
   - WHO (S04-H1) is for non-commercial use only.
   - MDN (S07-M1) is CC BY-SA, so the excerpt carries that licence.
   - All three are fine while the project stays free and non-commercial. Confirm that it will.
5. **Full page copies in `corpus_raw/`.**
   - These copies are local and gitignored, and are never sent to the model. They let `verify_corpus.py` re-check every excerpt.
   - The data boundary says to store at most 25 words per source.
   - Options:
     - (a) Keep them locally until submission, then delete them. *Recommended.*
     - (b) Delete them now. Re-verification is lost.
6. **Baymard.**
   - Baymard's terms also ban automated extraction from its website. The 2026-12-17 corpus build fetched Baymard pages with curl, which went against those terms.
   - The Baymard excerpts (each 25 words or fewer) are gone from the current corpus but remain in the public git history from commit 49cbbf6.
   - Options:
     - (a) Leave the history and record the issue. *Recommended:* rewriting history would change commit hashes that the frozen split (bc8232c) and the signed contract (a484362) are cited by.
     - (b) Rewrite history and force-push.
   - Separately: delete the local raw copies of all removed sources? These are 16 files in Claude Code's scratchpad (`removed_raw/`) and `corpus_raw/S03/S03-H1.txt` and `S03-M1.txt`.
7. **The optional W3C excerpt for S04** is no longer needed, because S04-A2 (ADA.gov, public domain) covers WCAG 2.1 AA. *Recommended:* leave it out.
