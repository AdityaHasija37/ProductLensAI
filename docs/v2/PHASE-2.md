# ProductLens AI 2.0, Phase 2: live provider (built, locked, not run)

**Branch:** `portfolio-v2`. This is continued development, not part of the evaluated academic submission.

**Spending decision:** on 2026-12-20 Aditya approved the Phase 2 spending plan and then asked that no real money
be spent. As a result:
- no live API call has been made;
- no API key or credit is needed;
- the cost measurement over 5 topics planned in ASSESSMENT.md §11 has **not** been done.

The per-run cost in ASSESSMENT.md (about $0.20–0.35) is still an estimate, not a measurement.

## What was built

- **`engine/claude_provider.py`:** the live research provider for the Claude API.
  - Haiku 5.5 runs web search (`web_search_20250305`, one search per call, Baymard blocked) and web fetch
    (`web_fetch_20250910`, one fetch per call, limited to the URL's own host).
  - Haiku 5.5 also extracts quotes and runs the semantic check.
  - Sonnet 5.5 plans, synthesizes and writes experiments, using strict JSON-schema outputs.
  - Sonnet calls turn on Anthropic's server-side fallback (`fallbacks: "default"`), so a request the model
    declines is retried on another model.
  - Every call is priced from the usage the API reports and charged to the run budget.
  - Pauses are resumed. A refusal, a truncated answer or non-JSON output fails the step.
- **The spend lock:** a real, billable client is created only when all three of these hold:
  - the code passes `allow_paid=True`;
  - the server environment has `PRODUCTLENS_ALLOW_PAID_CALLS=yes-i-accept-charges`;
  - an `ANTHROPIC_API_KEY` is set server-side.

  None of these is set anywhere, and the SDK isn't installed. A Console account with no credit also refuses
  calls, so that's a second backstop.
- **`engine/robots.py`:** ProductLens checks robots.txt itself before a URL reaches any fetcher.
  - Both its own user agent and Anthropic's fetcher (`Claude-User`) must be allowed.
  - A missing robots.txt (404) means allowed. Errors and timeouts mean not allowed.
- **`engine/schema.py` `to_json_schema`:** turns the engine's schemas into the structured-output format. Length
  limits aren't supported there, so the engine's own validator still enforces them on every reply.

## Tests (`tests_v2/test_claude_provider.py`, 13 tests, all offline)

- A fake client replays the synthetic fixture in the shape of real API responses. The full live path then
  produces the same labels as the fixture run (3 verified, the 42% claim downgraded).
- Baymard and robots-blocked pages are never requested.
- Tool versions, domain limits, models and structured-output settings are checked on every request.
- Search errors, fetch errors, PDFs, refusals, truncation and non-JSON answers all fail safely.
- Pauses are resumed and every part of the call is priced.
- The lock refuses every combination short of all three conditions, and the SDK is never imported.

## Open decision for Aditya

Live research for real products needs a paid or free model service. The Claude API has no free tier. Options:

1. **Stay locked (current state).** The public 2.0 demo shows example research labelled as such, and live mode
   stays off.
2. **A free tier from another provider** (for example Gemini's free API tier with Google Search grounding). It's
   free within quotas, but:
   - the quotas are unclear;
   - free-tier inputs may be used to improve the provider's products;
   - grounding has display and storage terms that need checking against storing quotes.

   It would be a second provider class behind the same interface and the same checks.
3. **Re-approve spending later.** Unlocking needs the three settings above. Nothing in the code changes.
