---
name: prospect-research
description: Researches the target company, its market and competitors, and produces the pre-pitch pack (so-what map, scored battlecards, presentation focus, synopsis). Use in stage 2 of a presales case; follows the PrePitch Prep method.
---

# Prospect research (stage 2)

## Purpose
Replace a generic pitch with a researched, target-specific wedge. This skill applies the PrePitch Prep method (Cowork skill `prepitch-prep`, codified 14 Sep 2026; reference run: SONDA) inside a presales case.

## Inputs
- Confirmed brief (target, country, department, stakeholders, pains).
- `01_context/context.md`.
- Playbook2: Themes, Outcomes, Pain Points, Benefits (with Evidence_Strength), Supporting Materials (External_Use_Status), Verticals, Regions, Audiences.

## Steps
1. **Research briefs** (company; executives and local operation; competitors and market). Every fact carries a URL; unverifiable items are written "not found".
2. **Brochure pass:** read the target's own product pages, brochures and case studies for every adjacent practice before calling anything a gap. In-house capability is never a gap.
3. **So-what pass:** for every segment the target serves that buys telematics, state partnership, own offering, adjacent offering or nothing, with evidence, and the implication for Scope (incumbent, complement, white space, build risk).
4. **Score 4 to 6 opportunities** 1 to 5 on: size and breadth of need; fit to Scope proof (Approved proof only counts fully); displaceability; urgency or trigger; contact reachability (weighted by the stakeholder lens). Equal weights unless PB set others; ties broken by size. One evidence line per score.
5. **Top three battlecards:** wedge, proposal, needs answered, competitor contrast (internal only), objections and answers, who decides, next step to ask for.
6. **Presentation focus:** problem statement in the target's terms; slide sequence; six discovery questions; call to action that converts the meeting into a process.

## Outputs (`02_research/`)
- `..._PrePitchPack_vX.Y_<LANG>.docx`, `..._PrePitchSynopsis_vX.Y_<LANG>.docx`, `..._OpportunityScoring_vX.Y.xlsx`.
- `research.json`: facts with source IDs, so-what map, scores, battlecards (consumed by solution-design and deck-builder).

## Rules
- Competitor names appear only in internal outputs.
- Never position Scope as a replacement for something the target builds; position as complement.
- Mark inferences `[Assumption]`. Internal outputs in US English.
