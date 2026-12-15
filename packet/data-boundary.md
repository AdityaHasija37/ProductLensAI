<!-- OUTLINE: unanswered -->
# Data boundary: ProductLens AI

Aditya Hasija · written: ____ (date) · gate document 2 of 6 · links: [brief](brief.md), [action-surface-map](action-surface-map.md)

> Label every source and file **public, synthetic, internal, personal, or unknown** by the real policy, not the label most
> likely to pass. Say where each comes from, who can get to it, how long it's kept, and how it's deleted.

## 1. Inventory
> Fill in one row per kind of data. The rows below are prompts. Add, merge or remove rows to match what you'll really have.

| Data | Label | Where it comes from | Where it's stored | Who can access it | Kept how long | How it's deleted |
|---|---|---|---|---|---|---|
| Scenario inputs (S01–S10 feature ideas) | | | | | | |
| Evidence corpus (public articles per scenario) | | | | | | |
| Planted-error copies (seeded mistakes) | | | | | | |
| Model outputs: drafts, briefs | | | | | | |
| Run logs (JSONL), cost/token records | | | | | | |
| Gate approval records | | | | | | |
| API key | | | | | | |
| Claude Code session transcripts | | | | | | |
| Your grading sheets (rubric scores) | | | | | | |

## 2. Questions you must answer
> **Copyright and terms:** can you commit full copies of the public articles to a public GitHub repo? If not, what do you
> store instead (URL plus short excerpts plus a fetch script? openly licensed sources only?) and what does that do to
> repeatability?

> **What leaves your machine:** in live mode, the corpus text and prompts go to Anthropic's API. Is that acceptable for
> every row above? What must never be sent?

> **Transcripts:** the assignment says "conversation transcripts stay on your machine," while Chapter 15 says to keep the
> Claude Code transcript as evidence. How will you square that: excerpts in the repo, the full transcript local only?

> **People:** does any person appear in a scenario or source (reviewers' names in quoted reviews, for example)? If so,
> what do you strip, and how could someone affected contest a result?

> **Unknowns:** anything you can't classify yet? Label it unknown and say who would know.

## 3. Exclusions
> What will the system never read or store? (For example: anything outside `corpus/`, paywalled content, private company
> data, your real files.)
