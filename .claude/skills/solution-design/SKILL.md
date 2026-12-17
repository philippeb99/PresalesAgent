---
name: solution-design
description: Designs the Scope solution for a presales case from pains, outcomes and requirements using Playbook2, and produces the solution design document and a bill of materials mapped to Zoho CRM products. Use in stage 4 of a presales case.
---

# Solution design (stage 4)

## Purpose
Map what the customer needs to what Scope sells, with proof, phasing and a bill of materials the proposal can price.

## Inputs
- Brief (stakeholders, pains, outcomes, current_state), `context.md`, `research.json`, `requirements.json`.
- Playbook2 (read-only): Pain Points, Customer Outcomes, Solutions, Modules, Features, Benefits, Supporting Materials, Verticals, Regions, Audiences.
- Product map (Playbook2 Module or Solution to Zoho CRM Product_Code). Until it is in Playbook2, use `OUTPUT/20261217_Project_Presales_Agent_ProductMapping_v0.1.xlsx` rows marked "Confirm" by PB.
- SharePoint knowledge: Platform Modules Guide, solution highlights, product manuals and documents.

## Steps
1. **Match pains and outcomes** to Playbook2 Pain Points and Outcomes. Direct links first (pain point to solution and feature); the route through outcomes widens the answer. Roll up hierarchies (an item tagged Latin America applies to Mexico). Report unmatched pains instead of guessing.
2. **Select the solution package first.** Prefer a sellable Solution product (for example Fleet Essentials, UBI Essentials, Assets and People 360) when it covers the need; add Modules or Features only for needs outside the bundle.
3. **Cover every requirement** from `requirements.json`; list any requirement not covered.
4. **Hardware and integrations:** keep installed devices where possible (hardware agnostic: trackers, CAN, dash cams, DMS, ADAS, OEM and third-party feeds, smartphones, BLE tags); list new hardware only where needed; list systems to integrate (ERP, HR, BI) and the method (Open API, SDK, Command and Control).
5. **Deployment:** Scope-hosted SaaS (Azure West Europe) or customer on-premise; data ownership; languages are not a constraint.
6. **Phasing** along the maturity journey: Track and Monitor, Manage and Comply, Analyze and Optimize, Predict and Act.
7. **Benefits and proof per stakeholder lens:** C-suite and finance get Strategic and Solution benefits with cost and risk proof; managers and users get Feature and Module benefits with workflow proof. Only Approved proof in client-facing text.
8. **Bill of materials** (`bom.json`): for each line the Product_Code, quantity basis (vehicles, users, accounts, hours), quantity, one-off or recurring, and the requirement or pain it answers. No prices.
9. **Gate G3.**

## Outputs (`04_design/`)
- `..._SolutionDesign_vX.Y_<LANG>.docx`: executive summary; understanding of needs; proposed solution (package, modules, features); architecture and integrations; hardware; deployment and security; phasing; benefits and proof; assumptions; requirements coverage table; open questions.
- `bom.json` and `..._BOM_vX.Y.xlsx`.

## Rules
- A BOM line with no confirmed product mapping stops the step with a question; never invent a Product_Code.
- Name products as Playbook2 and CRM name them; follow the agreed customer-facing names once set.
