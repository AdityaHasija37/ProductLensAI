# ProductLens AI 2.0, Phase 5: QA and evaluation

**Branch:** `portfolio-v2`. This is continued development, not part of the evaluated academic submission. Nothing
is deployed: the live Render service still runs the frozen academic demo.

All checks below were run by Claude on 2026-12-22. No paid service was used. Playwright, axe and one headless
browser were downloaded with Aditya's approval (see "End-to-end and accessibility tests").

## Acceptance criteria (ASSESSMENT.md §12)

| Criterion | Status |
|---|---|
| All suites pass | **Met.** See "Automated tests". |
| 3+ new users finish a demo and a live run and explain the four labels | **Not yet run.** The guide is ready in `USABILITY-WALKTHROUGH.md`, for Aditya to run with three people. The live-run part waits until live research is unlocked. |
| New evaluation reports quality, cost and time against a baseline, with limits | **Partly met.** The guardrail evaluation against a single-call baseline is done (`EVALUATION.md`). The live quality, cost and time comparison needs paid calls and hasn't been run. |
| Phase 3 carry-overs: plain language on the main path; 375, 768 and 1280 px; AA contrast; no critical accessibility findings | **Met, after fixes.** axe reports **zero** WCAG 2.2 A/AA violations of any severity on every page, at desktop and mobile size. |
| Phase 4 carry-over: one user can't read another's research | **Met at the API level** (tests). Not yet checked on a live Supabase database. |

## Automated tests

| Suite | Result |
|---|---|
| 2.0 suite (`tests_v2`, project venv) | 107 tests, OK (run 3 times in a row) |
| 2.0 suite, system Python without FastAPI | 107, OK, 45 skipped (the web tests need FastAPI) |
| Academic engine `tests/` | 67, OK |
| Academic web `web_tests/` | 23, OK |
| Frozen prompt files `eval/PROMPT-CONFIG-FREEZE.sha256` | 25 of 25 match |
| Academic files compared with `main` | No differences |
| End-to-end and accessibility (`web_v2/e2e`, Playwright and axe) | 44 tests on desktop and mobile, all passing (3 runs in a row) |

New in this phase:
- `tests_v2/test_security.py` (10 tests);
- `tests_v2/test_eval.py` (4);
- `tests_v2/test_ui_contrast.py` (1).

## Findings and fixes

| # | Area | Finding | Fix |
|---|---|---|---|
| 1 | Security | The "request too large" (413) response skipped the security headers (nosniff, frame denial, referrer policy). | Every response, 413 included, now goes through the same header step. Test added. |
| 2 | Security | The 512 KB size limit only checked the declared `Content-Length`. A chunked upload with no length could exceed it. | Bodies are read with a running cap, on both the 2.0 API and the academic proxy. Test added (640 KB chunked upload gets 413). |
| 3 | Layout | Below about 1170 px, phones and tablets included, page content touched the screen edges. `.page` reset the side padding that `.wrap` sets. (Phase 3 bug.) | `.page` now sets only top and bottom padding. Rechecked at 375, 768 and 1280. |
| 4 | Accessibility | The light grey for helper text (`--subtle`, #868c99) had 3.4:1 contrast, below the 4.5:1 AA minimum for normal text. | Darkened to #676d7b: 5.2:1 on white, 4.6:1 on the tinted backgrounds. A test now checks every text and background pair in the design tokens. |
| 5 | Plain language | The example used the developer word "Fixture" in its title, findings and source names, for example "[Fixture] Grocery delivery app". | Shown text now says "[Example]", "Example Research", "the sample panel" and "[Synthetic text, not real data]". The reserved test web addresses (`*.fixture.example`) are unchanged. The example is still labelled synthetic everywhere. |
| 6 | Plain language | The About page said "SHA-256 hash" with no explanation. | Now "a digital fingerprint (a SHA-256 hash), so any change after review shows up". |
| 7 | Error states | With no connection, pages showed the browser's raw message, "Failed to fetch". | Now: "Couldn't reach ProductLens. Check your connection and try again." with a Try again button. |
| 8 | Error states | Offline, a share link wrongly said "This link isn't available… revoked". | Only a real 404 shows that page. Other errors show the connection message and Try again. |
| 9 | Tests | Two 413 tests were flaky (about 1 run in 8). The server answers early and closes while the test is still uploading. | These tests now send only the oversized length header. 40 runs in a row passed. |
| 10 | Tests | Under system Python without FastAPI, the new security test file errored instead of skipping. | It now imports cleanly and skips. |
| 11 | Accessibility (found by axe) | On every page, the logo link's visible text ("ProductLens AI 2.0 preview") wasn't part of its spoken name ("ProductLens AI home"). Speech-control users who say what they see couldn't use it (WCAG 2.5.3, rated serious). | The spoken name now comes from the visible text. |

## Browser checks (Claude, local, desktop and emulated mobile)

Pages checked: home, New Research, My Research, About, the example brief, Sign in, a shared-link page and a
missing page.

- **Accessibility, scripted in the browser:**
  - one `h1` per page and no skipped heading levels;
  - every form field has a label;
  - every button and link has a name;
  - no duplicate ids or positive `tabindex`;
  - every `aria-describedby` points to an element that exists;
  - main, header, nav and footer landmarks are present;
  - a visible `:focus-visible` outline.

  A first pass flagged source links as unnamed. That was a false alarm: they sit inside collapsed evidence
  drawers, and their text is there.
- **Keyboard:** the finalize dialog opens as a true modal, moves focus inside, is labelled by its title, closes,
  and returns focus to the button that opened it.
- **Responsive:** no horizontal scroll and correct side margins on every page at 375, 768 and 1280 px.
- **Plain language:** the visible text of each page (excluding the brief's Advanced section) was checked against
  a list of technical words: api, json, schema, hash, token, endpoint, fixture, provider, pipeline, llm,
  payload, backend, frontend, regex, null, undefined, http. The main path is clean. The only hit is the explained
  "SHA-256 hash" on About.
- **Error states:** the example page and the shared page were checked offline and after recovery. A missing page
  shows "Page not found".
- **Console:** no errors or warnings except the 404s from the fake share links opened on purpose.

The Phase 4 sign-in and share flow was checked in the browser on 2026-12-21 against a local stand-in for
Supabase (PHASE-4.md). It wasn't repeated here, because no account code changed.

## Security review summary

- **Data access:** only the server reads and writes saved research, with the secret key, scoped to the signed-in
  user. The tables refuse direct browser access (RLS on, no policies, no grants). Tests show that malformed ids and
  share tokens, filter-injection attempts in paths, and bad or oversized sign-in tokens never reach the database
  layer.
- **Sign-in:** no cookies are used. Requests carry a Bearer token, so cross-site request forgery doesn't apply.
  The API sends no cross-origin headers, so other sites can't read it.
- **Injection:** HTML exports escape model and visitor text, even in a re-sealed brief someone posts. The export
  is a download with `default-src 'none'`. The app's CSP allows scripts only from this site.
- **Files:** eight path-traversal variants (encoded, double-encoded, backslash, nested) can't read files outside
  the built app.
- **Nothing exposed:** no API docs or OpenAPI schema, and no stack traces in error responses.
- **Secrets:** the Anthropic key isn't used (live research is locked). The Supabase secret key is read only on
  the server from the git-ignored `.env`. A check of the committed changes found no keys.

## End-to-end and accessibility tests

Installed on 2026-12-22 with Aditya's approval, as pinned dev dependencies, with install scripts turned off:
`@playwright/test` 1.66.1 (which pulls in `playwright` and `playwright-core`), `@axe-core/playwright` 4.14.1 and
`axe-core` 4.14.1. Playwright's headless Chrome (103 MB download) was installed on its own, into
`~/Library/Caches/ms-playwright`, outside the repo. The full Chrome and video tool were left out because the
tests don't need them.

`npm run e2e` builds the app and runs every test on a desktop (1280 px) and a mobile (375 px) browser. The servers
come from `web_v2/e2e/serve_test_app.py`, which is test-only: the app with accounts off, the app with accounts on,
and a fake sign-in service that keeps the "email" link for the test to read. No real Supabase project or email
is involved.

| File | What it checks |
|---|---|
| `e2e/app.spec.ts` | Home → example; labels and evidence drawers; finalize flow (button disabled until every issue is acknowledged) and the result in My Research; Markdown and HTML downloads; New Research validation, focus, save, edit and delete; `/academic/` still served; Page not found and a revoked link; offline message and recovery; navigation and no sideways scroll at each size |
| `e2e/accounts.spec.ts` | Draft while signed out; email-link sign-in (token removed from the address); move the draft to the account; finalize while signed in; create a share link; a separate signed-out browser opens it and doesn't see the owner's email; revoke, after which that browser sees "This link isn't available"; sign out clears the session; a used sign-in link is refused |
| `e2e/a11y.spec.ts` | axe (WCAG 2.0, 2.1 and 2.2, levels A and AA, colour contrast included) on every page, plus the open evidence drawer, the finalize dialog, the form with errors, and sign-in with accounts on. Any violation fails. |

The first run found one real issue (finding 11) and three mistakes in the new tests, all fixed. Copy-to-clipboard
still isn't confirmed: headless browsers block clipboard access.

## Not done in Phase 5, and why

| Item | Why | What it needs |
|---|---|---|
| Usability walkthrough with 3 new users | Needs real people | Aditya runs `USABILITY-WALKTHROUGH.md`. Results go in `USABILITY-RESULTS.md`. |
| Live pipeline vs single-call evaluation, with cost and time | Needs paid calls (no-spending rule) | A spending decision. Estimated $1.50–2.50 for 5 topics (estimate, not measured). |
| Accounts against a real Supabase project | Needs the free project | Aditya's setup in PHASE-4.md |

## Run

```bash
.venv/bin/python -m unittest discover -s tests_v2 -t .
```

```bash
python3 -m eval_v2.run_eval --print
```

```bash
cd web_v2 && npm run build
```

```bash
cd web_v2 && npm run e2e
```

## Update 2026-12-24 (run by Claude)

New tests for the sign-in change and account deletion:
- **End to end:** 52 tests on desktop and mobile, all passing twice in a row. Added:
  - a link opened in a different browser doesn't sign in;
  - an older-style link with tokens in the address fragment still works;
  - delete the account, after which its share link shows "This link isn't available";
  - axe on signed-in My Research and the delete-account dialog.
- **Python:** 119 tests pass. Added:
  - account deletion needs confirmation and removes everything;
  - swapped keys are refused;
  - the access log drops query strings;
  - the setup checker (`tests_v2/test_supabase_setup.py`): it never prints a key, and it reports missing SQL,
    open tables, email switched off and a paused project.
