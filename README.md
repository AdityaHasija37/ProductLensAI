# ProductLens AI

A research assistant that helps a product manager decide whether to build a **feature in a product that already
exists**, and what to test first. It returns a one-page decision brief: the biggest risks, the numbers to watch and the
first experiment to run. Every claim is labelled as backed by a verified source quote or as an assumption, and a person
approves the plan and the final brief at two human gates.

Aditya Hasija · final project for INFO 7375 *Prompt Engineering for Generative AI*, Northeastern University, Fall 2026

> **Status (2026-12-14): design under review. Nothing is built or run yet.** This repository has the build proposal
> and the planning documents. The planning documents are outlines of questions that Aditya will answer before any code
> is written.

## What's here
| File | What it is | Written by |
|---|---|---|
| [proposal/BUILD-PROPOSAL.md](proposal/BUILD-PROPOSAL.md) | What will be built, how, and how it will be evaluated | Claude Code (proposal for review) |
| [DECISIONS.md](DECISIONS.md) | Every scope decision: who made it, how, when | Aditya's decisions, logged |
| [packet/brief.md](packet/brief.md) | Need, owner, success, non-purposes | Headings: Claude Code · answers: Aditya, word for word (2026-12-14) |
| [packet/data-boundary.md](packet/data-boundary.md) | Every data source, labelled, with retention | Headings: Claude Code · answers: Aditya, word for word (2026-12-14) |
| [packet/action-surface-map.md](packet/action-surface-map.md) | What it can read, write, send, and on whose authority | Headings: Claude Code · answers: Aditya, word for word (2026-12-14) |
| [packet/plan.md](packet/plan.md) | Steps, budgets, stop and refusal paths, evaluation plan | Headings: Claude Code · answers: Aditya, word for word (2026-12-15) |
| [packet/gates.md](packet/gates.md) | Human approvals, each tied to exactly what was seen | Headings: Claude Code · answers: Aditya, word for word (2026-12-15) |
| [packet/pre-mortem.md](packet/pre-mortem.md) | Predicted failures, written before the build | Headings: Claude Code · answers: Aditya, word for word (2026-12-17) |
| [CONTRACT.md](CONTRACT.md) | Must do, must refuse, test list (written before the build) | Headings: Claude Code · answers: Aditya, word for word (2026-12-17) |
| [FRICTIONAL.md](FRICTIONAL.md) | Honest build log, in Aditya's words | Aditya |

Files still to be answered start with `<!-- OUTLINE: unanswered -->`. To list them:
```bash
grep -rl "OUTLINE: unanswered" .
```

## Planned (not built)
Python 3.11+, standard library only. Offline mock model by default; live runs through the Claude Code CLI (`claude -p`).
Details in [the proposal](proposal/BUILD-PROPOSAL.md).
