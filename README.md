# ProductLens AI

**Evidence-checked research briefs for product managers. Code, not the model, decides which claims count as
verified, and a person signs off before a brief is final.**

A PM describes a feature for a product that already exists and what it should achieve. ProductLens plans the
research, reads only permitted sources, and writes a brief. Every finding is labelled:

| Label | Meaning |
|---|---|
| **Verified** | The quote is word for word on the cited page, every number in the claim appears in that quote, and the meaning check agrees |
| **Interpretation** | A reading built on evidence that passed the checks, or a claim its quote supports only in part |
| **Hypothesis** | Plausible but not backed by evidence yet. This includes anything that failed a check |
| **Unknown** | An open question the research couldn't answer |

A reviewer has to acknowledge every open issue before the brief can be finalized. The final brief carries a
SHA-256 fingerprint of its whole content, so later edits can be detected. ProductLens never makes the
build or no-build decision.

Built by [Aditya Hasija](https://adityahasija.vercel.app/), with Claude Code.

## Two versions, kept apart

| | **Academic submission** | **ProductLens AI 2.0** (this branch) |
|---|---|---|
| What | Final project for INFO 7375 *Prompt Engineering for Generative AI*, Northeastern University, Fall 2026 | Continued development as a portfolio product, after submission |
| Code | `productlens/`, `productlens_web/` (unchanged since submission) | `engine/`, `app_v2/`, `web_v2/` |
| Exact version | Tag and release [`academic-submission-2026-12-20`](https://github.com/AdityaHasija37/ProductLensAI/releases/tag/academic-submission-2026-12-20) | Branch `portfolio-v2` |
| Docs | [README-ACADEMIC.md](README-ACADEMIC.md) | [docs/v2/](docs/v2/) |
| Evaluation | The evaluated results in `eval/` and `evidence/` cover **only** the academic version | A separate guardrail evaluation ([EVALUATION.md](docs/v2/EVALUATION.md)) |

**Hosted:** https://productlens-ai-demo.onrender.com/ still serves the academic demo. 2.0 replaces it at the same
address after the course grade is released, with the academic demo kept at `/academic/`
([PHASE-6-DEPLOY.md](docs/v2/PHASE-6-DEPLOY.md)). The first visit after a quiet spell can take about a minute.

## What works today

- **The example workflow**, end to end, with no account. It runs on a synthetic example, labelled as such
  everywhere:
  - the research brief with evidence drawers and the checks behind each label;
  - the risk register and experiments;
  - sources with caveats;
  - review and finalize;
  - Markdown, HTML and print downloads.
- **New Research:** the form, checked with the engine's own rules, saved as a draft.
- **Optional accounts** (Supabase, email link):
  - save drafts and finalized briefs;
  - create and revoke read-only share links;
  - delete the account and everything in it.
- **The academic demo** at `/academic/`, unchanged.

**Live research is switched off.** The live Claude provider is built and tested with stand-ins, but locked so it
can't spend money ([PHASE-2.md](docs/v2/PHASE-2.md)). It has never made a paid call. Its cost per run (about
$0.20–0.35) is an estimate, not a measurement.

## How it's built

```
web_v2/   React 19 + TypeScript (Vite)   →  pages, brief view, review dialog, accounts UI
app_v2/   FastAPI                          →  /v2/api/*, security headers, /academic/ proxy, accounts
engine/   Python standard library only     →  plan → discover → read → synthesize → check → label → brief → finalize
Supabase  Auth (email link, PKCE) + Postgres, reached only by the server with the secret key
```

- **Labels are decided by code.** The model proposes; `engine/labels.py` applies the quote, number and
  citation checks and the meaning-check verdict, and fails closed when a check is missing.
- **Sources respect permissions:**
  - `robots.txt` is checked before every fetch;
  - blocked hosts are refused, with Baymard blocked at the owner's request;
  - only short quotes and a page hash are stored, never full pages.
- **Accounts are server-side:**
  - browsers never read the tables; row level security is on with no public access;
  - every query is scoped to the signed-in user;
  - the secret key never leaves the server.
- **Security headers:** a strict Content-Security-Policy with no inline scripts, no framing, and size-capped
  request bodies. Share links, sign-in pages and saved research are marked `noindex` and `no-store`.

## Run it locally

Needs Python 3.12 and Node 23 (tested on 3.12.14 and 23.2.0).

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-v2.txt
cd web_v2 && npm ci --ignore-scripts && npm run build && cd ..
.venv/bin/python -m app_v2 --port 8780      # then open http://127.0.0.1:8780
```

Accounts are off unless `.env` has the three `SUPABASE_*` settings. See
[SUPABASE-SETUP.md](docs/v2/SUPABASE-SETUP.md), and check a setup with `.venv/bin/python -m app_v2.check_supabase`
(read-only, never prints a key).

## Tests and evaluation

| Suite | Command | Result (last run 2027-01-01) |
|---|---|---|
| Engine, server, accounts, security, setup checker | `.venv/bin/python -m unittest discover -s tests_v2 -t .` | 119 passed |
| Browser end-to-end and accessibility (Playwright and axe, desktop and mobile) | `cd web_v2 && npm run e2e` | 52 passed |
| Academic suites (unchanged) | `python3 -m unittest discover -s tests` and `-s web_tests` | pass |

The guardrail evaluation ([EVALUATION.md](docs/v2/EVALUATION.md)) uses 39 synthetic cases, with no model calls:
- **Unsafe "verified" labels:** accepting the model's own proposal labels all 25 unsafe cases verified. The 2.0
  engine labels 7 of them verified. All 7 are cases where the meaning check itself was fooled.
- **Cost of the strictness:** it refuses 8 of 14 supported claims, which become hypotheses for the reviewer.
- **What this doesn't cover:** the cases are small and synthetic, and no real model produced them. The planned
  comparison of the live pipeline with a single model call has **not** been run, because it needs paid calls.

No usability study has been run yet ([USABILITY-WALKTHROUGH.md](docs/v2/USABILITY-WALKTHROUGH.md)).

## Documents

- [ASSESSMENT.md](docs/v2/ASSESSMENT.md): the 2.0 plan, decisions and risks.
- The phase records:
  - [PHASE-1.md](docs/v2/PHASE-1.md): engine;
  - [PHASE-2.md](docs/v2/PHASE-2.md): locked live provider;
  - [PHASE-3.md](docs/v2/PHASE-3.md): web app;
  - [PHASE-4.md](docs/v2/PHASE-4.md): accounts;
  - [PHASE-5.md](docs/v2/PHASE-5.md): QA;
  - [PHASE-6-DEPLOY.md](docs/v2/PHASE-6-DEPLOY.md): deploy steps.
- [CASE-STUDY.md](docs/v2/CASE-STUDY.md): the problem, decisions, evaluation and who did what.
- [HOW-IT-WORKS.md](docs/v2/HOW-IT-WORKS.md): a plain-language explanation for non-technical readers.
- [README-ACADEMIC.md](README-ACADEMIC.md): the academic project, its evaluation and its audit.
