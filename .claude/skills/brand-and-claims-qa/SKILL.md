---
name: brand-and-claims-qa
description: Checks every presales output against Scope claim, consent, brand, language and pricing rules before release, and blocks release on any failure. Use in stage 8, after each output is built and again after each language pass.
---

# Brand and claims QA (stage 8)

## Purpose
Nothing leaves a presales case with an unverified claim, a forbidden name, the wrong language or a leaked price.

## Checks

| Area | Check | Severity |
| --- | --- | --- |
| Claims | Every factual claim traces to a Playbook2 Supporting Material with External_Use_Status "Approved", or a cited public source | Block |
| Claims | "To verify" or "Internal only" material in a client-facing output | Block |
| Claims | Forbidden or conditional wording from the claims register (for example "superior" for FNOL and reconstruction, eCall instead of "eCall-like", ISO 27001 "certified") | Block |
| Figures | Scale figures (250,000+ vehicles, 33 million trips a month) used without current verification | Block |
| Names | Competitor names in client-facing outputs | Block |
| Names | Customer names without Consent_Status "Granted" | Block |
| Pricing | Prices in any document before G4; Scope partner prices in an end-customer document | Block |
| Pricing | Document totals differ from the Zoho Quote read back | Block |
| Language | Client-facing English not in UK spelling; internal files not in US spelling | Fix |
| Language | Slogan "Let's go further, together." translated | Fix |
| Brand | Template, logo and contact match `branding`, `issuer` and `template_profile`; Scope contact is hello@scopetechnology.com and scopetechnology.com | Fix |
| Style | Em dashes, superlatives, placeholders left in, text overflow | Fix |
| Coverage | Every requirement in `requirements.json` answered; every stated pain addressed or listed as not covered | Fix |

## Steps
1. Run the checks per output and per language.
2. Write `08_qa/QA_<output>_<pass>_<LANG>.md`: each finding with location (page, slide, cell), rule, severity, proposed fix.
3. Apply "Fix" items automatically where the fix is mechanical; re-check.
4. Any "Block" item stops release and goes to the requester or the owning approver.

## Rules
- QA never adds new claims; it removes or flags.
- Record the claims register and Playbook2 snapshot dates used.
