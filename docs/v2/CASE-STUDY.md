# Case study: ProductLens AI

**Evidence-checked research briefs for product managers.** Aditya Hasija · 2026 · built with Claude Code.

## The problem

Before committing to a feature, a PM wants a quick, honest read on the evidence:
- Does it tend to help?
- What could go wrong?
- How would we test it?

AI assistants can write that summary in seconds. But they also produce sentences that look sourced and aren't: a
quote the page never said, a number that drifted, a claim stretched beyond its source. The hardest part isn't
writing the brief. It's knowing which sentences to trust.

## The bet

Don't ask the model to be careful. **Make trust something code decides and a person signs off.**
- The model proposes findings and cites quotes.
- Code checks each quote against the page, word for word.
- Code checks that every number in a claim appears in its quote.
- A separate model check judges whether the quote means what the claim says.
- A finding is labelled **verified** only if everything passes. Otherwise it becomes an interpretation,
  hypothesis or unknown, with the reason shown.
- A reviewer must acknowledge every open issue before the brief is final. The final brief carries a SHA-256
  fingerprint of its whole content.

## How it evolved

| When | Version | What changed |
|---|---|---|
| Oct 2026 | Pitch | Started as an "AI Product Failure Lab", then reframed as research and decision support for PMs |
| Dec 2026 | **Academic submission** (INFO 7375, Northeastern) | A command-line pipeline with three research agents, a frozen corpus of sources, code checks, an evaluator and two human approval gates. Preserved as tag [`academic-submission-2026-12-20`](https://github.com/AdityaHasija37/ProductLensAI/releases/tag/academic-submission-2026-12-20) ([README-ACADEMIC.md](../../README-ACADEMIC.md)) |
| Dec 2026 – Jan 2027 | **2.0, portfolio version** | Rebuilt as a web product: a new engine, a React app, optional accounts and share links, accessibility and security testing. The academic demo stays available at `/academic/` |

## Decisions and trade-offs

Each of these is recorded in [ASSESSMENT.md](ASSESSMENT.md) or the phase documents.

- **Reliability over polish.** The academic version narrowed the pitch's web platform to a command-line tool, so
  that it could be evaluated properly. The web app came after.
- **No spending.** The live research provider is built but locked behind three separate switches, and has never
  made a paid call. The public version shows the full workflow on a clearly labelled synthetic example. Cost: the
  planned live evaluation hasn't been run.
- **Keep one URL and preserve the graded work.** The public address stays the same. 2.0 replaces the academic demo
  only after the grade is released, and the academic demo keeps running, unchanged, at `/academic/`.
- **Accounts without exposing data.**
  - Supabase handles email-link sign-in (PKCE).
  - Browsers never touch the database: row level security is on with no public access.
  - Only the server reads and writes, scoped to the signed-in user.
  - Users can delete their account and everything in it.
- **Source permissions.** `robots.txt` is checked before every fetch, blocked hosts are refused, and only short
  quotes are stored.

## What the evaluation shows (and doesn't)

A guardrail evaluation ([EVALUATION.md](EVALUATION.md)) ran 39 synthetic cases through the real labelling code,
with no model calls:

| | Accepting the model's own word | ProductLens 2.0 |
|---|---|---|
| Unsupported or overstated claims labelled "verified" | 25 of 25 | **7 of 25** |
| True claims refused "verified" | 0 of 14 | 8 of 14 |

- **The two kinds of check catch different failures.** Code stops fabricated quotes, changed numbers and missing
  citations. The meaning check stops contradictions and over-generalisations. On its own, the best of the two still labels 15 of 25 verified.
- **The remaining 7 are cases where the meaning check itself was fooled.** That's why a person still signs off.
- **The strictness has a cost:** reworded quotes and numbers written differently ("0.24" against "24%") are
  refused.
- **Limits:**
  - the cases are small, synthetic and written for the test;
  - no real model produced them;
  - the comparison of the live pipeline with a single model call needs paid calls and hasn't been run.

Other testing (as of 2027-01-01):
- **Python:** 119 tests on the engine, server, accounts and security.
- **Browser:** 52 Playwright tests on desktop and mobile, including axe accessibility checks (WCAG 2.2 AA) on
  every page and dialog.
- **Real Supabase project:** sign-in, save, share, revoke and delete were all checked.

No usability study has been run on 2.0 yet.

## Who did what

- **Aditya:**
  - chose the problem and scope;
  - wrote the academic plan, pre-mortem and contract in his own words;
  - reviewed and approved the source corpus;
  - arranged the outside tester for the academic version and recorded the demo;
  - made the 2.0 product decisions above;
  - set up the hosting and Supabase accounts himself.
- **Claude Code:** wrote the code, tests and most of the documentation, and ran the checks reported here.

## What's next

- Switch the public URL to 2.0 ([PHASE-6-DEPLOY.md](PHASE-6-DEPLOY.md)).
- A three-person usability walkthrough ([USABILITY-WALKTHROUGH.md](USABILITY-WALKTHROUGH.md)).
- If spending is approved: the live evaluation against a single-call baseline, with measured cost and time.
- Handle numbers written in different forms, so true claims aren't refused as often.
