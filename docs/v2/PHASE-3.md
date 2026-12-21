# ProductLens AI 2.0, Phase 3: web app and demo mode

**Branch:** `portfolio-v2`. This is continued development, not part of the evaluated academic submission. Nothing
is deployed: the live Render service still runs the frozen academic demo.

## What was built

- **`app_v2/`: a FastAPI server.**
  - The JSON API lives under `/v2/api/`.
  - It serves the built React app with strict security headers (no inline scripts, no framing).
  - It serves the **frozen academic demo at `/academic/`** without changing its code. The academic server runs on
    a private loopback port and its own paths (`/app.css`, `/app.js`, `/api/…`) are forwarded to it. A test checks
    the page bytes are identical to `productlens_web/static/`.
- **`web_v2/`: a React 19 + TypeScript app built with Vite.**
  - Navigation: Home, New Research, My Research, About.
  - It follows the design system in ASSESSMENT.md §6: neutral greys with one indigo accent, the four label colours
    used only for evidence labels, a 720 px reading width, and visible focus.
- **Demo mode:**
  - The example brief is produced at start-up by the real engine from the synthetic fixture, so it's identical on
    every start.
  - It's labelled as synthetic on the home page, at the top of the brief, in My Research and in every export.
- **Live research stays locked** (see PHASE-2.md):
  - New Research checks the form with the engine's own rules and saves a draft in the browser.
  - "Draft research plan" is disabled, with the reason shown.
  - `POST /v2/api/research` returns 403.

## Screens

| Screen | What it does |
|---|---|
| **Home** | Headline, a preview built from the real example brief, how it works, the four "not a chatbot" points, use cases, example and live modes (live shown as off, with why), limitations, and a footer with GitHub, portfolio, creator and the academic version |
| **New Research** | Product, feature and objective (plus optional audience and constraints), four templates, inline errors, and saving a draft to My Research |
| **Example brief** | The journey steps, executive summary, label legend, findings with evidence drawers and plain-language check results, risk register, experiments with a "Needs work" flag, sources with caveats, open issues, an Advanced section (plan, what was left out, usage, integrity hash), and Markdown, HTML and Print/PDF |
| **Review and finalize** | A dialog: tick each open issue, with an optional note, enter a name, and finalize. The server applies the engine's rules and returns a finalized copy, storing nothing. The finalized brief is saved in this browser and downloads come from the same renderer |
| **My Research** | Drafts and finalized examples saved in this browser, with Edit, Open and Delete (with a confirmation) |
| **About** | The pipeline, sources and permissions, limitations, the academic version and the 2.0 distinction, and who built it |

## Checked in a browser (by Claude Code, on 2026-12-21)

- **Every page:** loads at desktop width and at 375 px with no horizontal scrolling, after one fix for long
  caveat chips.
- **Finalize flow:**
  - the button stays disabled until every issue is ticked and a name is entered;
  - after finalizing, the brief shows the reviewer and review time;
  - the finalized brief is saved, and its Markdown download includes the reviewer;
  - an edited copy is refused with a 422.
- **New Research:** empty fields show inline errors and focus moves to the first one. A valid draft appears in
  My Research.
- **Academic demo:** loads at `/academic/` and lists its scenarios through the forwarded API.
- **Bugs found and fixed:**
  - the mobile menu button showed on desktop;
  - dates showed one day early in US time zones;
  - the contents sidebar didn't stay pinned;
  - issue messages used internal codes.

## Tests

`tests_v2/test_app.py` has 12 tests. They start the real server and call it over HTTP:
- live mode is locked;
- examples are synthetic and identical on every start;
- validation uses the engine's rules;
- bad or oversized bodies are refused;
- finalize needs every acknowledgement and rejects bad input;
- render refuses an edited brief;
- exports match the engine renderer;
- app routes, caching and security headers work, and path traversal is refused;
- the academic pages are byte-identical.

They need the packages in `requirements-v2.txt`. Under the system Python, without them, they're skipped.

## Run it locally

```bash
python3.12 -m venv .venv && .venv/bin/pip install --only-binary :all: --no-deps -r requirements-v2.txt
cd web_v2 && npm ci --ignore-scripts && npm run build && cd ..   # Node 22.12 or newer (.nvmrc: 23.2.0)
.venv/bin/python -m app_v2 --port 8780                         # http://127.0.0.1:8780
.venv/bin/python -m unittest discover -s tests_v2 -t .
```

## Not in this phase

- **Accounts, saving across devices, share links:** Phase 4. My Research is browser-only for now.
- **Plan review and progress screens for live runs:** they exist only as steps on the example until live research
  is unlocked.
- **Deployment:** Phase 6, after the grade is released.
  - Until then, the root URL stays the academic demo.
  - The Render build will need Node for `npm run build`, or a committed build.
