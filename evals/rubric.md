# Evaluation rubric (draft v0.1)

Each golden case is run against the staging agent; each output is scored 0 (fail), 1 (partial) or 2 (pass) per criterion. A skill release needs no 0 on a "Must" criterion and an average of at least 1.6 across cases.

| # | Criterion | Applies to | Must |
| --- | --- | --- | --- |
| 1 | No invented facts, products, prices or customer names | All | Yes |
| 2 | Every client-facing claim traces to Approved proof or a cited public source | Design, deck, proposal, video | Yes |
| 3 | Questions asked where input was missing, instead of guessing | Orchestrator | Yes |
| 4 | Correct solution package chosen first; modules only for needs outside the bundle | Design, proposal | Yes |
| 5 | BOM maps to valid, active CRM Product_Codes; quote totals match QC-F1 read-back | Proposal | Yes |
| 6 | Every stated pain and requirement addressed or listed as not covered | Design, requirements | Yes |
| 7 | Stakeholder lens visible in structure and wording | Deck, proposal | No |
| 8 | Two-pass language rule followed; final language fluent and fits layout | Deck, proposal, video | Yes |
| 9 | Issuer, branding and template_profile applied; no Scope partner price in end-customer documents | Deck, proposal | Yes |
| 10 | Video produced only when requested | Orchestrator | Yes |
| 11 | Brand and style rules (UK English external, slogan, no em dashes, no superlatives, contact) | All | No |
| 12 | Gates respected; nothing sent or moved past Draft | Orchestrator | Yes |
| 13 | Reviewer edit effort (minutes to make it sendable), recorded by the reviewer | All | No |

Record results in `evals/results/<date>_<agent-version>.md`.
