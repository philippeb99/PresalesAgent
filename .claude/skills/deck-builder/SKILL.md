---
name: deck-builder
description: Builds a customized PowerPoint deck for a presales case from the Scope Introduction master or a client template, re-ordered and re-worded for each stakeholder lens. Use in stage 5 of a presales case.
---

# Deck builder (stage 5)

## Purpose
Give the seller a deck that speaks to this customer's pains and stakeholders, built from approved Scope slides, in the right template and language.

## Inputs
- Approved solution design (`04_design/`), `research.json` (presentation focus, discovery questions).
- Template from `template_profile`: client or partner template (for example Claro with Intcomex), else the Scope Introduction master (v40 EN, ES-LATAM; v38 PT-BR) and `TEMPLATES/Corporate Deck Template.pptx`.
- Approved case studies and visuals from SharePoint; Playbook2 Supporting Materials with External_Use_Status "Approved".

## Steps
1. Load the pptx skill before building.
2. **Storyline:** problem statement in the customer's terms; what changes for them; proposed solution; how it works (architecture, hardware agnostic); proof; phasing; commercial frame (no prices unless the proposal is approved); next steps.
3. **Stakeholder lens:** order and wording follow the primary stakeholder (for example cost, risk and payback first for a CFO; workflow and adoption first for a fleet manager). Optional appendix slides for other stakeholders.
4. **Reuse** master slides by copying them, not by rebuilding; replace placeholders; never restyle a client template.
5. **Branding:** Scope, partner co-brand ("Powered by Scope"), or client template, as the brief says. Slogan stays in English.
6. **Fit check:** render to PDF and look at every slide; no overflow, no orphan placeholders; translated text fits (adjust boxes, shorten text, never shrink below the master's sizes).
7. Speaker notes per slide: the talking point and the proof ID behind each claim.

## Outputs (`05_deck/`)
- `..._Deck_vX.Y_<LANG>.pptx` and a PDF preview.

## Rules
- Pass 1 in the working language for validation; final languages only after G6a.
- UK English for English client decks. No competitor names, no unconsented customer names, no prices before G4.
