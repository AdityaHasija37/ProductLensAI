<!-- OUTLINE: unanswered -->
# Contract and test list: ProductLens AI

Aditya Hasija · written: ____ (date, **before Claude implements**) · links: [brief](packet/brief.md), [action-surface-map](packet/action-surface-map.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md)

> This is "the gate" device: the contract and tests you wrote before Claude implemented. Write the tests as plain
> sentences ("Given …, when …, then …"). Claude will turn them into pytest, and you check that each pytest test says what
> your sentence says. That split goes in SOURCES.md.

## 1. Must do
> What the workflow must do, in a few lines.

## 2. Must refuse
> Chapter 15's examples: publishing, reading outside the approved sources, counting a passage as support when it doesn't
> support the claim. What are ProductLens's?

## 3. Done (an observable state)
> Copy or tighten section 4 of the brief.

## 4. A wrong version your checks must catch
> Describe a run that finishes, reads well, and leaves the wrong state. If your tests can't tell it apart from a correct
> run, the gate isn't finished. Later, Claude will be asked to build a deliberately wrong version that passes your tests,
> to check whether they're too weak.

## 5. What this build may claim
> A bounded local result under recorded conditions. What may it **not** claim?

## 6. Test list (at least one per line in action-surface-map "Never" and per pre-mortem row you can test)
> Areas to cover: quote check (exact match, near-miss, fake source ID), malformed model output, missing corpus file, path
> outside `corpus/`, unknown tool, budget hit, revision limit, evaluator failure, partial result, gate hash mismatch,
> refuse/defer at each gate, mock-vs-live labelling, no secrets in logs.

| # | Given | When | Then |
|---|---|---|---|
| T1 | | | |
