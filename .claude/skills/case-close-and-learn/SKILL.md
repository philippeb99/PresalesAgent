---
name: case-close-and-learn
description: Closes a presales case, files the final outputs, writes a case summary to Zoho CRM Notes (on approval), and proposes learnings for curator review. Use in stage 9 when a case is delivered or its Deal is won or lost.
---

# Case close and learn (stage 9)

## Purpose
Every case leaves a clean record and makes the next case better, without letting one case change later outputs unreviewed.

## Steps
1. **File:** confirm the final versions in the case folder; mark released files in `state.json`.
2. **Case summary** (`09_close/case_summary.md`): client, outputs, languages, issuer, solution package, quote reference, gates and approvers, skill versions, time per stage.
3. **CRM note (on the requester's go-ahead):** summary note on the Deal titled "Presales Agent case <case_id>", with "Created by Scope Presales Agent".
4. **Learnings candidates** (`09_close/learnings_candidates.md`), each one with evidence:
   - Requester edits: compare agent drafts with the final released files; list wording, structure or content changes that recur.
   - Approver rejections and their reasons (G2 to G6b).
   - Win or loss reason from the Deal, when available.
   - Gaps found: missing Playbook2 proof, missing product mapping, missing template.
5. **Hand to the curator.** Accepted candidates are written to the `presales-learnings` store by the curator, one topic per file, as the seed files show. Nothing is written there automatically.

## Rules
- Learnings are rules or lessons, not client data: no prices, no personal data, no confidential client content.
- A learning that contradicts an existing file is raised as a conflict for the curator, not merged.
