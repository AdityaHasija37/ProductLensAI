<!-- OUTLINE: unanswered -->
# Pre-mortem: ProductLens AI

Aditya Hasija · written: ____ (date, **before any build**) · gate document 6 of 6 · links: [plan](plan.md), audit-note (later)

## Lead entry: the controlled failure you will stage
> One dated sentence, written before the run: the failure you'll trigger on purpose, and what you expect **each**
> mechanism (the agent, the evaluator, the code check, the gate) to do with it. The audit note will later show what really
> happened, so make it specific enough to be wrong.

**Date:** ____ **Prediction:** ____

## Failure table
> At least one row per category. Make each one specific to ProductLens. Detection = what notices it (a test? a code check?
> you?). Owner = who acts. Residual risk = what's left after the response.

| Failure | Category | How it would show up | Detection | Owner | Response | Residual risk |
|---|---|---|---|---|---|---|
| | Misleading success (looks done, is wrong) | | | | | |
| | Source doesn't support the claim (quote is real, meaning isn't) | | | | | |
| | Evaluator rubber-stamps (same model grading itself) | | | | | |
| | Prompt injection from a corpus article | | | | | |
| | Invalid tool call / malformed model output | | | | | |
| | Stale state (resume after gate with changed inputs) | | | | | |
| | Duplicate action (run resumed twice, brief written twice) | | | | | |
| | Budget overrun / runaway loop | | | | | |
| | Mock output mistaken for a live result | | | | | |
| | Privacy exposure (key or transcript in repo or logs) | | | | | |
| | "All claims deleted" scores 100% grounded | | | | | |
