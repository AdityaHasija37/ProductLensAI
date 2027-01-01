# ProductLens AI 2.0: assessment and plan

**Status:** a proposal for Aditya's approval. No implementation has started.
**Written by:** Claude Code, 2026-12-20, on branch `portfolio-v2`.

**The academic version is preserved:**
- tag `academic-submission-2026-12-20`, commit 677cbee;
- a GitHub release under the same name;
- an identical tree in the course repository at `fc1fe26`.

Everything below is continued development. The original evaluation does not cover any of it.

---

## Decisions I need from you

| # | Decision | My recommendation |
|---|---|---|
| D1 | Architecture: one Render service (FastAPI and a React single-page app) with Supabase, instead of Next.js on Vercel | **Yes.** This keeps `productlens-ai-demo.onrender.com` as the product's real address (§7) |
| D2 | Provider for live research | **Claude API.** Sonnet 5.5 writes, Haiku 5.5 extracts and checks, with Claude's web search and fetch. About $0.25 per run, an estimate to be measured in Phase 2 (§8) |
| D3 | Spending caps | $0.50 per run, $2 per day across the site, and a $15 monthly limit that you set in the Claude Console |
| D4 | What the URL shows during grading | Keep the academic demo, byte for byte, at `/academic/`, with a link to it from every page. Don't switch the root URL to 2.0 **until your grade is released** (§11, Phase 6) |
| D5 | Who can run live research | **Signed-in users only** (Google sign-in or an email link), 3 live runs per person per day. Demo mode needs no account |
| D6 | Keeping the free tiers awake | A free GitHub Actions job pings Render every 14 minutes and Supabase weekly. Render's paid Starter plan ($7 a month) is the alternative (§9) |

---

## 1. Audit of the current product and architecture

### What exists
- **Backend:** a Python, standard-library-only command-line tool.
  - It runs fixed scenarios through three persona agents (market, customer, risk), an evaluator, and two gates bound to a hash.
  - Run state lives in files under `runs/`.
  - 67 tests cover it.
- **Web interface:** a presentation layer added after the evaluation.
  - It's a standard-library HTTP server that runs the CLI in subprocesses, with 23 tests.
  - It's deployed on Render free in mock-only mode.
- **Live mode:** works only on a developer machine, through the local `claude -p` login.

### Worth keeping
1. **Labels decided by code.** A claim counts as supported only if its exact quote is in the source text and every number in it appears in that quote. This is the product's real differentiator.
2. **The plan approved before research, and the brief approved before export,** each bound to a hash of what was approved.
3. **Hard budgets** checked before every model call, and stop conditions decided by code.
4. **Honest labelling:** unknowns and hypotheses shown as such, and a summary that "supports a decision; it does not make one".
5. **The evaluation habit:** a baseline comparison, a held-out set and failure cases.

### What the evidence says to drop or change
- **The three-persona architecture.**
  - In the academic evaluation the full workflow used **9.3× the calls at 5.4× the cost** of a single prompt.
  - Unsupported claims didn't improve at all on held-out scenarios (1 → 1).
  - Actionability was 3.5 against a bar of 4.0, and 3 of 10 workflow runs ended partial.
  - Personas are an implementation idea, not a user need. *Recommendation:* one code-orchestrated pipeline, which can run parallel calls *per research question* rather than per persona (§8).
- **Ten frozen scenarios as the only input.** These make it a demo, not a product.
- **Mock fixtures as the public experience.** They repeat the same three quotes in every section (S4), so they undersell the product.
- **Files as the database, and a subprocess per action.** These mean no accounts, isolation, sharing or reliable resume.
- **The typed name at the gates.** It's accountability theatre (W2); real accounts replace it.

### Open defects carried into 2.0 (from ROADMAP.md, the independent audit and the stranger run)

| ID | Defect | Fix in 2.0 |
|---|---|---|
| R1 | Model text can forge a "[supported]" line | Labels live in structured fields, never in model text. All model text is escaped when rendered. Regression test: a claim containing `\n[supported]` renders as plain text |
| R2 | A malformed evaluator response is silently accepted | Structured outputs with a strict schema. Anything that fails validation fails *closed* (`check_failed`, which blocks finalizing) |
| R3 | The Gate 2 hash covers only the screen text | Hash the **canonical JSON of the whole brief**, sources, excerpts and caveats included. `verify` re-renders from that JSON and compares |
| R4, S2 | Crashes leave a run stuck in `running` | A state machine of persisted, idempotent steps with a heartbeat. A stale run becomes `interrupted` and resumes from its last completed step |
| R5 | Prompt hashes are never re-checked | Prompt hashes are pinned in code and checked before each call; a mismatch stops the run |
| R6 | The cost ledger isn't used for CLI live runs | One budget service for every live call: per run, per user per day, and site-wide per day |
| R7 | Commands overwrite committed evidence | Evaluation output goes to new, timestamped folders and never overwrites |
| R8, R9 | Batch approvals; approvals record no review depth | No batch approvals. To finalize, each open issue must be acknowledged by its id, and the time spent reviewing is recorded |
| R10 | Weak experiment schema | A required, typed experiment schema (§7 of the brief spec), with numeric thresholds and duration checked by code |
| R11 | Approved sources left unread | Gate 1 edits the plan's questions and excluded domains. The brief reports sources found but not used |
| S1 | EOFError at a CLI prompt | The CLI stays academic-only. 2.0 has no interactive prompts |
| S3 | HTML and Markdown exports differ | One renderer from one JSON, so HTML, Markdown and print-to-PDF match. A test compares the fields |
| S4 | Repetitive findings | Duplicate detection: two claims may not cite the same quote. Similar claims are merged during synthesis, and code checks the result |
| S5 | A confusing budget display | Demo mode shows no cost. Live mode shows the remaining daily allowance in plain words |
| W2, W3 | No authentication; guessable links; a 300-run cap | Supabase Auth with row-level security. Share links carry 128-bit random tokens and can be revoked. Data is retained per user, not capped site-wide |
| — | Duplicate claim ids | Code assigns ids, not the model |

---

## 2. UX audit of the current web interface

The audit is grounded in the shipped code (`productlens_web/static/`, frozen) and the stranger run.

| Problem type | What the current interface does | Why it hurts |
|---|---|---|
| **Information overload** | The landing page has **9 sections and about 1,000 words**, including evaluation statistics, a comparison table and a transparency essay | The value proposition is lost. Recruiters skim for 10 seconds |
| **Can't do the core job** | On New research, the product, feature and objective are **read-only**; you pick one of 10 scenarios | The single most important workflow, "research *my* idea", is missing |
| **Test tools exposed to users** | "Seeded test run: Plant F3 / Plant F9" sits on the main form | It's an evaluation harness, meaningless to a PM, and suggests the product is a lab exercise |
| **Too much technical language** | "Gate 1/2" appears 23 times, "hash"/"sha256" 23, plus "operator", "fixture", "events", "SEEDED" and "MOCK" | Implementation words in the main path. A PM wants "Review plan", "Finalize brief", "Example" |
| **Confusing navigation** | Workspace, New research, Runs and How it works, plus a hash router and a separate landing page | "Workspace" and "Runs" overlap, and "How it works" duplicates the landing page |
| **Empty-state noise** | The Workspace shows KPI cards before any research exists | It shows numbers about nothing |
| **Poor hierarchy on the run page** | A stepper, next-step guidance, a "before you decide" checklist, the exact gate text, the hash and the decision cards all appear at once | The decision is buried. The hash is integrity plumbing and belongs under Advanced |
| **Redundant information** | Six tabs (Findings, Sources, Checks & review, Metrics, Activity, Approvals), and evidence repeated in Findings and Sources | Three of the six tabs are execution details |
| **Weak output** | Mock experiments read "Objective metric (e.g. completion rate)" with a generic +2 pp; findings repeat across sections | The brief doesn't look useful, which is the whole point |
| **Inconsistent exports** | The HTML leaves out each experiment's method and cohort, and the uncited sources (S3) | Users lose trust when formats disagree |
| **Missing guidance** | No help writing a good objective, and no explanation of what "supported" means where the label appears | Users can't tell what to type, or how far to trust a finding |
| **Missing states** | No saved research, no sharing, an "interrupted" state only in the web layer, no mobile treatment for the long gate text | The basics of a real product are absent |
| **Too many badges** | MOCK, LIVE and SEEDED badges plus five label colours | It's visual noise; badges should mean something |

**Assumptions I'd challenge:**
1. **"Approve the final brief" as a ceremony.** For one PM, "approval" really means *finalize a version* that can be shared with integrity. *Proposal:* a "Finalize brief" step with a short checklist of open issues to acknowledge. The integrity hash moves under Advanced.
2. **Live research for anonymous visitors.** That invites abuse and costs. Recruiters will mostly use demo mode. *Proposal:* live mode needs sign-in, with a small daily allowance.
3. **Demo mode built from synthetic fixtures.** *Proposal:* demo mode replays **real live runs recorded once**, labelled "Example research recorded on <date>". It's fast, free, honest, and shows real quality.
4. **PDF export through a server-side PDF library.** *Proposal:* a print stylesheet plus the browser's "Save as PDF". That needs no dependency, and its content matches the HTML.
5. **"Watch research progress" in detail.** Show 4–5 plain-language steps with counts, such as "Found 14 sources · Checked 9 quotes". Agent internals go under Advanced.

---

## 3. Recommended positioning

**Headline:** Validate product ideas with evidence, not assumptions.

**Subhead:** Describe a feature idea. ProductLens researches it on the open web and shows exactly which source says what. It flags the risks and drafts experiments you can run. You approve the research plan and finalize the brief.

**How it differs from a chatbot**, in four lines:
1. **Every finding links to an exact quote,** and code checks that the quote is really in the source.
2. **Evidence, interpretation, hypothesis and unknown are labelled separately,** by code rather than by the model's say-so.
3. **You approve the research plan before any searching,** and finalize the brief before sharing.
4. **Experiments come with metrics, thresholds, guardrails and a decision rule,** not advice.

**Target users:** product managers and product-minded founders validating a feature before committing roadmap time, plus PM students and career-switchers. *Not for:* market sizing with paid databases, or anything that needs company-internal data.

---

## 4. Simplified user journey

The eight steps become four screens:

| Journey step | Screen | What the user sees |
|---|---|---|
| 1–2. Describe the product, feature and objective | **New Research** | Three fields (product, feature, what success looks like), plus optional audience and constraints. Templates and examples. One button, "Draft research plan" |
| 3–4. Review and approve or modify the plan | **Plan review** | 4–8 research questions, editable, grouped Market, Customers and Risks; the source types to search and the domains to exclude; the expected time and allowance used. Buttons "Start research" and "Edit" |
| 5. Watch progress | **Researching** | 4–5 plain steps with live counts. The user can leave; the run continues and appears in My Research |
| 6–7. Review the findings and finalize | **Brief** | Executive summary first; sections with evidence drawers; open issues to acknowledge; "Finalize brief" |
| 8. Save, share or export | **Brief (finalized)** | Share link (read-only, revocable), Markdown and HTML download, Print / Save as PDF |

---

## 5. Revised information architecture

```
Home (public landing)
New Research ── Plan review ── Researching ── Brief ── (Finalized: share and export)
My Research (list: drafts, in progress, needs review, finalized, interrupted → Resume)
About ProductLens (how it works, limitations, the case study, the academic evaluation, link to /academic/)
Advanced (inside each brief, closed by default): timeline, model calls, cost, checks, integrity hash, raw JSON
Shared brief (public read-only page from a share link)
/academic/ (the frozen INFO 7375 demo, unchanged, labelled as the evaluated version)
```

**Primary navigation:** Home · New Research · My Research · About ProductLens, plus Sign in or the avatar.

---

## 6. Screen-by-screen redesign plan

**Design system** (one stylesheet of design tokens, no UI kit sprawl):
- **Colour:** neutral greys plus one accent (deep indigo), and four semantic colours used *only* for evidence labels.
  - Verified: green.
  - Interpretation: blue.
  - Hypothesis: amber.
  - Unknown: grey.
- **Type:** system font stack (Inter if self-hosted), scale 14/16/20/28/40.
- **Layout:** 8-point spacing, a 720 px reading width for briefs, 1120 px for app pages.
- **Components:** Button, Input, Textarea, Select, Disclosure, Dialog, Toast, StepList, EvidenceLabel, SourceCard and BriefSection. No nested cards.
- **States:** every screen has loading (skeleton), empty, error (what happened and what to do) and success states.
- **Accessibility:** WCAG AA contrast, keyboard paths, visible focus, reduced motion.

| Screen | Contents | Removed compared with today |
|---|---|---|
| **Home** | Hero with headline, subhead and two CTAs ("Try an example", "Start your research"); a real screenshot of a brief; three-step "how it works"; four PM use cases; the "differs from a chatbot" list; demo vs live modes; an honest limitations paragraph; a footer with GitHub, portfolio and creator | Evaluation tables, comparison table, transparency essay (moved to About) |
| **New Research** | Three fields with examples as placeholders; a "Use a template" menu (feature validation, pricing change, onboarding change, new market); demo examples as cards for signed-out users | Scenario grid, read-only fields, plant options, mode toggle |
| **Plan review** | Editable questions; source scope; excluded domains; expected time and allowance; "Start research" | Gate text, hash, checklist wall |
| **Researching** | A StepList with counts; "You can leave this page"; Cancel | Activity log (moved to Advanced) |
| **Brief** | Summary card (key findings, top opportunities, major risks, evidence strength, unknowns); sections for market, customers, risks, experiments and sources; evidence in drawers; a legend; open issues; "Finalize brief" | Six tabs, metrics tab, approvals tab |
| **Finalize dialog** | Acknowledge each open issue by id; an optional note; then Finalize | Typed operator name |
| **My Research** | A table: title, status, updated, and an action (Open, Resume, Delete) | KPI cards |
| **About** | How it works, the architecture diagram, data and sources policy, limitations, the academic evaluation summary, a link to `/academic/` | — |
| **Shared brief** | A read-only brief with "Shared by …" and the date it was finalized | — |

The first working increment will be clickable screens running on demo data, before any styling polish.

---

## 7. Proposed technical architecture

```
Browser ── https://productlens-ai-demo.onrender.com ── Render web service (one service, same URL)
             ├─ /              React (Vite and TypeScript) single-page app, built static files served by FastAPI
             ├─ /api/*         FastAPI (Python 3.12): auth check, research state machine, budget service
             ├─ /academic/*    the frozen INFO 7375 web demo (mock only), mounted unchanged
             └─ background     an in-process worker that runs one research step at a time; every step persisted
Supabase: Postgres (projects, runs, steps, sources, evidence, claims, briefs, shares, usage) plus Auth (Google, email link), with row-level security
Anthropic API: key stored only as a Render environment variable
```

| Dependency | Why it's needed | Alternative rejected |
|---|---|---|
| FastAPI and uvicorn | Typed JSON API, validation, async, simple to host on Render | Keeping the standard-library server: no request validation, no async, hand-rolled security |
| React, Vite and TypeScript | A real component model for a multi-screen app with live updates | Next.js: server rendering isn't needed behind sign-in, and it would mean a second deployment or porting the Python engine. The URL must stay on Render |
| Anthropic Python SDK | Messages API, structured outputs, web search and fetch, retries | Raw HTTP or agent frameworks (LangChain and similar): more code and weaker guarantees |
| Supabase (Postgres and Auth) | Persistence, accounts and row-level isolation in one free service, which you already use in Sillage and Touchline | Render Postgres free (expires after 30 days); files (lost when the service restarts) |
| pydantic | One schema for model outputs, the API and the brief JSON | — |
| Playwright (development only) | End-to-end browser tests | — |

**Not added:** Redis or Celery (one worker is enough at this scale), a vector database (there is no private corpus to search), or a server-side PDF library (print stylesheet instead).

**Engine reuse:** the academic `productlens/` package stays frozen on its tag. 2.0 gets a new `engine/` package. It ports the proven checks (exact quote, number in quote, budgets, the hash) with their tests, and adds the new ones.

**Why the job runs inside the web service:**
- A step-wise state machine survives restarts: each step is idempotent and its result is stored before the next starts.
- A live run takes about 1–3 minutes. While the user's page polls, the free service stays awake.
- If Render restarts mid-run, the run becomes `interrupted` and resumes from its last completed step.

---

## 8. Live research strategy

### Pipeline
This is one orchestrated workflow, not autonomous personas. Steps 3 and 4 run in parallel per question.

1. **Plan** (Sonnet 5.5, structured output): 4–8 research questions grouped Market, Customers and Risks, plus search queries and the source types to prefer. *The PM edits and approves the plan.*
2. **Discover:** Claude web search, with at most 2 queries per question and 12 per run.
   - Code normalises URLs and removes duplicates.
   - The domain blocklist (with `baymard.com`, by your standing rule) and a `robots.txt` check run *before* any page is fetched.
3. **Read and extract:** Claude web fetch on the top pages (15 per run at most, with `max_content_tokens` capped). Haiku 5.5 extracts candidate quotes for each question, with citations.
4. **Check by code:**
   - the quote appears verbatim in the fetched text;
   - every number in the claim appears in the quote;
   - a publication date is present (freshness);
   - a quality tier is assigned by publisher type: government or academic, industry research, reputable media, vendor, forum.
5. **Synthesize** (Sonnet 5.5, structured output):
   - Findings may cite **evidence ids only.**
   - Each finding is typed: *verified evidence*, *interpretation* (with the ids it builds on), *hypothesis*, or *unknown*.
   - Code assigns ids, rejects findings that cite unknown evidence, and merges duplicates.
6. **Semantic check** (Haiku 5.5, strict schema): does each quote support the claim, partly support it, or contradict it?
   - Contradictions between sources are surfaced as findings of their own.
   - A malformed check blocks finalizing (fixes R2).
7. **Experiments** (Sonnet 5.5, strict schema): hypothesis, audience, method, primary metric, baseline assumption, threshold, duration, guardrails and decision rule. Code validates that the threshold is numeric with a unit, and checks the duration and the guardrail.
8. **Assemble** the brief JSON. The hash covers all of it. HTML, Markdown and print views render from it.

**Licensing and permissions:**
- Store only short excerpts (at most 300 characters each), with attribution and a link.
- Never republish whole pages.
- Respect `robots.txt` and the blocklist, and offer a removal contact on the About page.

**Not yet checked:** whether Anthropic's fetcher applies `robots.txt` itself. ProductLens will check it anyway before allowing a URL.

### Demo mode
- **What it is:** 4–6 real live runs, recorded once with your approval, stored as finalized briefs and replayed.
- **Cost and speed:** instant and free.
- **Labelling:** "Example research recorded on <date>; not run for you now."

### Provider options and estimated cost per live run
These are **estimates, to be measured in Phase 2.** Prices are as published on 2026-12-20.

| Option | Models and tools | Estimated cost per run | Pros | Cons |
|---|---|---|---|---|
| **A (recommended)** | Claude Sonnet 5.5 ($2 / $10 per million tokens) to plan and synthesize; Haiku 5.5 ($0.10 / $0.50) to extract and check; web search at $10 per 1,000 searches; web fetch with no fee beyond tokens | About **$0.20–0.35**: roughly 12 searches at $0.12, Sonnet at about $0.12, Haiku under $0.02 | One vendor; citations with the exact cited text; strict structured outputs; fits the existing checks | Pay as you go; the Claude API has no free tier (minimum $5 of credit) |
| B (cheapest) | Tavily search (1,000 free credits a month) and Haiku 5.5 for everything | About **$0.02–0.05** | Nearly free | Lower synthesis quality; one more vendor; Tavily's terms need checking |
| C (free tier) | Gemini with Google Search grounding | **$0** within quota | Free | Quotas are unclear and disputed in Google's own forums; grounding has display and storage terms that clash with storing evidence; less control over exact page text |

**Monthly cost at a realistic portfolio volume** (about 60 live runs a month under option A):
- Claude: about **$12–20**, with the hard caps in D3.
- Render: $0, or $7 for Starter.
- Supabase: $0.
- Domain: none, because the URL stays the same.

---

## 9. Security and cost

- **Credentials:** the Anthropic key and the Supabase service key exist only as Render environment variables, never in the browser or the repository. The browser holds only the Supabase public key, under row-level security.
- **Isolation:** every row carries `owner_id`, enforced by row-level security, plus server-side checks. Share pages read through a token and expose only finalized briefs.
- **Abuse and cost:**
  - live runs need sign-in;
  - 3 live runs per user per day;
  - per-IP rate limits on every endpoint;
  - a site-wide daily budget with a kill switch;
  - a per-run cap;
  - the monthly spend limit in the Claude Console as the backstop.
- **Prompt injection:**
  - fetched pages are treated as untrusted data, and no tool takes actions;
  - extraction runs under a strict schema;
  - model text is always escaped when rendered (fixes R1);
  - the current security headers are kept (CSP, frame denial, nosniff).
- **Privacy:**
  - a privacy note on the About page;
  - users can delete their research and account;
  - no personal data in logs;
  - visitors' typed text in demo mode isn't stored.
- **Supply chain:** pinned dependencies, lockfiles, Dependabot and secret scanning on GitHub.
- **Free-tier risks:**
  - Render sleeps after 15 minutes idle and takes about a minute to wake. One service kept awake fits Render's 750 free hours a month.
  - Supabase free projects pause after 7 days without activity, so a weekly keep-alive job is needed.
  - Both keep-alives need checking against each provider's terms. Render Starter ($7 a month) removes the sleep problem.

---

## 10. Prioritized backlog

**Must (P0):**

| ID | Item |
|---|---|
| P0-1 | `/academic/` mount of the frozen demo, plus a site-wide link to it |
| P0-2 | New `engine/` with the audit fixes R1–R5 and R10, each with a regression test |
| P0-3 | Live pipeline (§8), with budgets and the blocklist and `robots.txt` check |
| P0-4 | New Research → Plan review → Researching → Brief → Finalize |
| P0-5 | The brief structure (summary, market, customers, risks, experiments, sources) with evidence drawers and the four labels |
| P0-6 | Accounts (Supabase Auth), My Research, resume of interrupted runs |
| P0-7 | Matching HTML and Markdown exports, plus print to PDF |
| P0-8 | Demo mode from recorded real runs |
| P0-9 | New landing page and About page |
| P0-10 | Security controls in §9; loading, empty and error states; responsive layout |

**Should (P1):**

| ID | Item |
|---|---|
| P1-1 | Share links (read-only, revocable) |
| P1-2 | Templates |
| P1-3 | Contradiction findings shown prominently |
| P1-4 | Source quality and freshness shown on each source |
| P1-5 | A usage page ("2 of 3 live runs left today") |

**Could (P2):**

| ID | Item |
|---|---|
| P2-1 | Regenerate a single section |
| P2-2 | Duplicate a project with a changed objective |
| P2-3 | Team workspaces |
| P2-4 | Calendar or Jira export of experiments |

**Won't, for now:** real A/B test execution, paid market databases, mobile apps, multiple personas, or a chat interface.

---

## 11. Phased plan, with a working increment at the end of each phase

| Phase | Scope | What you'll see |
|---|---|---|
| 0. Preserve (done) | Tag, release and `portfolio-v2` branch | The GitHub release page |
| 1. Engine core | `engine/`: schemas, state machine, deterministic checks, the audit fixes; recorded HTTP fixtures; **no paid calls** | A test report; a CLI dry run producing brief JSON, Markdown and HTML that match |
| 2. Live research (needs your spending approval) | Claude integration, discovery, extraction, synthesis, checks, budgets; **measured cost and time** over 5 real topics | 5 real briefs with measured cost and time each; your go or no-go on option A |
| 3. New UX with demo mode | React app: landing, New Research, Plan review, Researching, Brief, About; demo from recorded runs; FastAPI serving it; `/academic/` mounted | A local URL to click through, plus screenshots for desktop and mobile |
| 4. Accounts and persistence | Supabase Auth and database, My Research, resume, finalize, exports, share links, usage limits | A local URL with sign-in |
| 5. QA and evaluation | Unit, integration, Playwright end-to-end, security tests, accessibility (axe), responsive checks, error states; a stranger usability walkthrough; **a new evaluation of the pipeline against a single-call baseline** (separate from the academic results) | A QA report and the new evaluation report |
| 6. Deploy and portfolio | A preview Render service first, then the existing `productlens-ai-demo` service (same URL) **after your grade is released**, with `/academic/` kept; the portfolio case study | The live 2.0 site and the updated portfolio |

## 12. Acceptance criteria

- **Phase 1:** each of R1, R2, R3, R4, R5, R10 and S3 has a failing-then-passing regression test. Malformed model output never yields a "verified" label. A killed run resumes and produces the same brief hash. All tests pass with no network.
- **Phase 2:**
  - 5 real topics outside the old 10 scenarios each produce a brief in under 4 minutes, at an average cost of $0.40 or less (both measured).
  - 100% of verified findings pass the exact-quote check against stored page text.
  - No blocked domain is fetched.
  - A budget overrun stops the run cleanly with a labelled partial brief.
- **Phase 3:**
  - A first-time user starts a demo and reads a brief without help (checked in Phase 5).
  - The main path has no technical terms (checked against a word list).
  - Layouts work at 375, 768 and 1280 px.
  - Contrast is AA and there are no critical axe findings.
  - `/academic/` serves byte-identical files to the tag.
- **Phase 4:**
  - User A cannot read user B's research (tested through the API and row-level security).
  - The share token has 128 bits and revoking it works.
  - Usage limits are enforced.
  - HTML, Markdown and print contain the same fields (tested).
- **Phase 5:**
  - All suites pass.
  - Three or more new users each finish a demo and a live run, and correctly explain the four labels.
  - The new evaluation reports quality, cost and time against the baseline, with its limits, honestly.
- **Phase 6:**
  - The same URL serves 2.0.
  - `/academic/` and the GitHub release are linked.
  - Monitoring and the spending kill switch are verified.
  - The portfolio builds locally and its links work.

## 13. Portfolio integration plan

- **Repository:** `AdityaHasija37/v0-portfolio-website-design`, built with Next.js 16, Tailwind and shadcn-style components, deployed at adityahasija.vercel.app.
- **Today:** it has a "Building now" concept card (`app/components/productlens-feature.tsx`, neo-brutalist style) next to `TouchlineFeature` and `SillageFeature`.
- **Plan:**
  - Replace the concept card with a released-project card in the **same visual language**:
    - real screenshots taken from the live app;
    - links to the live app, GitHub and the case study;
    - an honest one-line status.
  - Add a case study page, or a section in the About page of ProductLens linked from the card, covering:
    - problem, target users, strategy, key features and architecture;
    - evaluation methodology, results and limitations, academic and 2.0 kept separate;
    - responsible AI, decisions and trade-offs (for example "why I cut the multi-agent design"), and the roadmap.
  - Only measured numbers, and no business outcomes.
  - Verify locally with `pnpm build` and `pnpm dev` before you deploy. Navigation and the other projects stay unchanged.

---

**Sources for prices and limits** (checked 2026-12-20):
- [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [Tavily credits](https://docs.tavily.com/documentation/api-credits.md)
- [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits.md.txt) and the grounding-quota discussion in [Google's forum](https://discuss.ai.google.dev/t/clarification-about-google-search-quota-limits-across-gemini-models-2-0-2-5-etc/108517)
- [Render free tier](https://render.com/docs/free)
- [Vercel Hobby](https://vercel.com/docs/plans/hobby)
- [Supabase pricing](https://supabase.com/docs/pricing)
