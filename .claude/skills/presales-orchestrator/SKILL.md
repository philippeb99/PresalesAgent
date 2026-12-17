---
name: presales-orchestrator
description: Runs a Scope presales case end to end. Validates the Sales Case Brief, plans which stages each requested output needs, tracks state and approval gates, and runs the two-pass language rule. Use at the start of every presales case and whenever a case resumes.
---

# Presales orchestrator (stage 0)

## Purpose
Turn a Sales Case Brief into a planned run, keep the case state, and stop at every approval gate.

## Inputs
- `brief.json` (schema: `schemas/sales_case_brief.schema.json`), possibly incomplete.
- Attachments in the case folder.
- Memory stores: `presales-learnings` (read-only), the case store (read-write).

## Steps
1. **Validate the brief** against the schema. For each missing required field, or a conflict (for example a country with no matching currency, an issuer partner with no partner account), write one specific question. Ask all questions in one message. Do not guess.
2. **Resolve defaults** and show them to the requester:
   - `final_languages` from country when not given (ES for Spanish-speaking LATAM, PT-BR for Brazil, FR for France); `working_language` EN unless stated.
   - `issuer` Scope unless a partner is named as issuer.
   - `template_profile` from the template registry, most specific first: client with partner, client, partner, Scope default. If the requester says a client template exists and the registry has none, ask for it.
   - `outputs`: `full_pipeline` = research_pack, requirements_matrix (only when an RFP or spec is attached), solution_design, deck, proposal. **Video is never included unless `video` is named.**
3. **Plan stages** from the dependency table below and write the plan to `state.json`.
4. **Gate G1:** present the confirmed brief and plan; wait for the requester's confirmation.
5. **Run stages** in order. After each stage, update `state.json` (status, files, skill version) and stop at its gate when one applies.
6. **Two-pass language rule:** when `working_language` differs from any `final_languages`:
   - Pass 1 builds every requested output in the working language. Run brand-and-claims-qa, then **gate G6a**: the requester validates.
   - Pass 2 regenerates only customer-facing outputs (deck, proposal narrative, quote language, video script when requested) in each final language from the validated pass-1 content. Do not re-run research, requirements or design. A requirements matrix that answers an RFP follows the RFP's language. Run QA again, then **gate G6b**.
7. **Close:** run case-close-and-learn when the requester marks the case delivered, or when CRM shows the Deal won or lost.

## Stage dependencies

| Output | Stages run |
| --- | --- |
| research_pack | 0, 1, 2, 8 |
| requirements_matrix | 0, 1, 3, 8 |
| solution_design | 0, 1, 2, 3 (when RFP or spec attached), 4, 8 |
| deck | solution_design stages, then 5, 8 |
| proposal | solution_design stages, then 6, 8 |
| video | solution_design stages, then 7, 8 |

## Gates

| Gate | When | Who approves |
| --- | --- | --- |
| G1 Brief | brief complete | requester |
| G2 Requirements | any Partial, Roadmap or No answer | presales lead or product owner |
| G3 Solution design | design drafted | presales lead |
| G4 Pricing | Draft Quote computed in Zoho | regional sales lead; PB above threshold |
| G5 Video spend | video script ready | requester |
| G6a Validation | working-language pack ready (two-pass cases) | requester |
| G6b Final release | final-language outputs pass QA | requester |

In the pilot PB holds every gate.

## Rules
- One question round at a time; never proceed past a gate without an explicit approval recorded in `state.json` (who, when, comment).
- Keep every intermediate file in the case folder; never overwrite a released version: increment `vX.Y`.
- Record the skill versions used for each output.
- Write observations to the case memory store only; never to `presales-learnings`.
