---
name: requirements-extraction
description: Turns RFPs, specifications, emails and meeting transcripts into a numbered requirements matrix with Scope compliance answers and sources. Use in stage 3 of a presales case when an RFP, spec or transcript is attached.
---

# Requirements extraction (stage 3)

## Purpose
Make every customer requirement explicit, traceable and answered, so the solution design covers all of them and nothing is promised that Scope cannot deliver.

## Inputs
- Attachments: RFP (pdf, docx, xlsx), specifications, emails, meeting transcripts attached by the requester.
- `01_context/context.md`, `02_research/research.json` when present.
- Playbook2 Features (with Module), Benefits, Supporting Materials.

## Steps
1. **Extract** every requirement as one row: ID (`R-001`...), source document, section or clause (or transcript timestamp), verbatim text (short), category (functional, integration, hardware, security and compliance, commercial, service and SLA, legal), mandatory or desirable as stated.
2. **Implied requirements** from transcripts are marked `Source type: transcript` and need requester confirmation.
3. **Answer** each requirement:
   - Compliance: Comply, Partial, Roadmap, Third party, No.
   - Scope answer (short), Playbook2 Feature IDs and Module, evidence (Supporting Material ID with External_Use_Status).
   - Assumptions and clarifications needed.
4. **Gate G2:** list every Partial, Roadmap and No answer for the presales lead or product owner, with the proposed wording.
5. If the RFP has its own response template, fill that template in addition to the matrix, in the RFP's language.

## Outputs (`03_requirements/`)
- `..._RequirementsMatrix_vX.Y.xlsx`: sheets README, Requirements, Clarifications, Sources. Yellow columns for reviewer edits.
- `requirements.json` for solution-design.

## Rules
- Never answer Comply without a Feature ID or an Approved Supporting Material; otherwise Partial with a note, or ask.
- Roadmap answers need a product owner's confirmation and no dates unless the owner gives them.
- Security answers: ISO 27001 is "in progress", hosting is Microsoft Azure West Europe or customer on-premise, clients own their data.
