---
name: case-context
description: Gathers what Scope already knows about a presales target from Zoho CRM, Meeting Scribe, Outlook and SharePoint, and writes a dated context file. Use in stage 1 of every presales case before research or design.
---

# Case context (stage 1)

## Purpose
Start every case from what Scope already knows, so research and design do not repeat or contradict earlier conversations.

## Sources (read-only)
| Source | What to pull |
| --- | --- |
| Zoho CRM | Account (by name and website), Contacts, open and closed Deals with Stage, Amount, Closing_Date, Owner, `Hot_Action`, `Total_SW`, `Total_HW`; Notes (newest first); Quotes on those Deals (number, stage, currency, totals); Deployment_Plans and Agreements for the account |
| Meeting Scribe | Meetings and transcripts mentioning the company or named stakeholders; summaries and action items |
| Outlook (Microsoft 365) | Threads with the company's domain in the last 12 months: subject, date, participants, commitments made |
| SharePoint | Earlier case folders and proposals for the account; RFP documents already filed |
| Learnings store | Files under `/segments/` and `/countries/` matching the target; `/accounts/<client>.md` if present |

## Steps
1. Identify the Account. If more than one CRM Account matches, ask which one; do not merge.
2. Pull each source. COQL rule: wrap the first two AND conditions in parentheses when three or more are chained.
3. Write `01_context/context.md`:
   - Relationship summary (5 lines): status, history, last contact, owner.
   - Stakeholders known (name, title, last interaction, stance if stated).
   - Stated pains and outcomes, each with its source and date.
   - Commitments already made by Scope (dates, scope, prices quoted), each with source.
   - Open items and contradictions with the brief (for example a different fleet size).
4. Return contradictions to the orchestrator as questions.

## Rules
- Quote prices and commitments only as recorded, with record IDs or email dates.
- Personal data: keep only business contact details needed for the case.
- Transcripts may contain confidential client material: summarize, do not copy whole passages.
