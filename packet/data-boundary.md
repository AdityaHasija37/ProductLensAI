# Data boundary: ProductLens AI

Aditya Hasija · written: 2026-12-14 · gate document 2 of 6 · links: [brief](brief.md), [action-surface-map](action-surface-map.md), [plan](plan.md)

> **Provenance:** the answers below are Aditya's own text, typed in chat on 2026-12-14 (interview round 2) and copied word
> for word by Claude Code (the table was converted from tab-separated text to Markdown, with the wording unchanged).
> Claude Code wrote the headings and questions. Raw copy: [round 2](../interview/round-2-raw.md).

## 1. Inventory: labels, retention and deletion

| Data | Label | Retention and deletion |
|---|---|---|
| Scenario inputs | Synthetic | Retained with the project for reproducibility. Deleted when no longer required. |
| Source excerpts | Public | Retained with the project, subject to source permissions. Removed if permission or copyright concerns arise. |
| Planted-error copies | Synthetic | Retained as evaluation evidence, clearly labelled as intentionally incorrect. Deleted when no longer required. |
| Model outputs and briefs | Synthetic | Retain selected outputs as evaluation evidence. Delete unnecessary drafts within 30 days of submission. |
| Run logs | Internal | Retain sanitized evaluation logs with the project. Delete unnecessary raw logs within 30 days of submission. |
| Gate approval records | Internal | Retain sanitized records with the project to demonstrate accountability and traceability. |
| Claude Code transcripts | Internal | Keep locally until course grading is finalized, then delete when no longer needed. Never commit full transcripts. |
| Grading sheets | Internal | Retain evaluation scores and methodology with the project. Delete unnecessary working copies after grading. |

Deletion means removing the relevant local files and repository copies where applicable. If sensitive information is accidentally committed, it must also be removed from Git history; deleting the latest file alone is insufficient.

## 2. Copyright and terms

I am comfortable storing a maximum of 25 words per source, or fewer if the source has stricter restrictions, unless its license explicitly permits more. Each excerpt must include its source URL, title and access date. If the source's terms prohibit quotation, I will exclude it and find an alternative.

## 3. What leaves the machine (live mode)

I am comfortable sending synthetic scenario inputs, approved public excerpts and the necessary sanitized model outputs, including planted errors during evaluation, to Anthropic in live mode. Personal information, confidential company data, credentials, raw transcripts, internal logs, approval records and grading sheets must not be sent.

## 4. Transcripts

Full Claude Code transcripts will remain on my local machine. Only relevant, dated and sanitized excerpts demonstrating important decisions, failures or corrections will be included in the repository, provided this is permitted by the assignment.

## 5. People

Individual customer and reviewer names, usernames, contact information and other identifying details should be excluded from the corpus. If removing identifying information changes a quotation's meaning or prevents reliable verification, I will exclude that excerpt entirely.
