<!-- OUTLINE: unanswered -->
# Plan: ProductLens AI

Aditya Hasija · written: ____ (date) · gate document 4 of 6 · links: [gates](gates.md), [pre-mortem](pre-mortem.md), [brief](brief.md)

> Steps that each produce evidence, with dependencies, stop conditions, budgets, triggers for replanning, and refusal
> paths. Numbers, not "reasonable limits."

## 1. The loop
> Fill in one row per step. The draft order from the scope discussion was: intake → research plan → **gate 1** → read
> corpus → market / customer / risk agents → code checks → evaluator → at most one revision → **gate 2** → write brief.
> Change it if you disagree.

| # | Step | Depends on | Evidence it leaves (what file or log line?) | If it fails |
|---|---|---|---|---|
| 1 | | | | |

## 2. Budgets and stop conditions
> Give numbers. The maximum number of steps per run? Model calls? Tokens? Dollars per run, and in total for the
> evaluation? Revisions per section? What does the system do when it hits each limit: stop with a partial brief, or fail?

> The stop condition can't be "the model said it was done." What exactly ends a run successfully? What ends it unsuccessfully?

## 3. Refusal paths
> Which inputs should it refuse up front? (For example: a request for a go/no-go verdict, a scenario with no corpus, a
> person's private data.) What does a refusal look like in the output and the log?

## 4. Triggers for replanning
> What finding mid-build would make you reopen this plan? (Chapter 15: a later finding can reopen an earlier decision;
> log the reopening and why.)

## 5. Evaluation plan
> **Split, frozen before tuning:** which scenarios are development and which are held out? How will you prove the split
> came first (a commit hash with a date)?

> **Comparison:** A (one prompt) vs C (full workflow). Run B as well, or not? How many runs each?

> **Planted failures (at least 5):** which error types, how many copies each, and how many clean controls?

> **Metrics and thresholds, set before running:** which numbers, and what result would count as "no, this doesn't help"?

> **Limits:** what can 10 scenarios graded by you alone *not* show?
