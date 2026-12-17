---
name: proposal-builder
description: Prices a presales case through the Zoho CRM Deal, Quote and quote document pipeline and drafts the narrative proposal, including partner-issued and client-template proposals. Use in stage 6 of a presales case.
---

# Proposal builder (stage 6)

## Purpose
Produce a priced proposal that matches hand-built Scope quotes: the agent chooses products and quantities, Zoho sets every price.

## Inputs
- Approved solution design and `bom.json`.
- Brief: issuer, commercial (currency, term, billing frequency, partner deal, withholding tax), template_profile, recipient.
- Zoho CRM: Deal, Account, Contacts, Price_Lists and Price_List_Lines, Partner_Discounts, Withholding_Tax_Rates, Products, Bundle_Components.

## Steps
1. **Confirm recipient details and the price list to use** (Retail or Partner) with the requester before any CRM write.
2. **Resolve the Deal** (crm_deal_id, or by Account). Creating a Draft Deal requires the requester's go-ahead.
3. **Currency:** the requester's nominated currency; else the prospect country's currency when a Price List exists for it (USD, EUR, BRL, GBP, ZAR, MXN, COP); else USD, recorded in Pricing_Notes.
4. **Price list:** Retail in that currency with the latest Valid_From not after today and status Available; for partner deals the Partner list for that partner, with Partner_Discounts applied by QC-F1.
5. **Quote lines from the BOM:** Solution products first; Module or Feature lines only for items outside the bundle; hardware, services and connectivity as their own lines. Unmapped lines stop the step with a question.
6. **Write a Draft Quote** (Quote_Stage Draft): Deal, Account, Contact, Currency, Term_Months, Billing_Frequency, Quote_Language, Include_Partner_Quote, Include_Withholding_Tax, Pack_Collateral matched to the solution, Pricing_Notes listing every assumption. Never set Primary_Quote.
7. **Read back** the totals QC-F1 writes (Customer_Monthly, Customer_Upfront, Customer_TCV, Partner_TCV, Partner_Margin, WHT_Uplift) and verify each line against the price list.
8. **Narrative proposal:** sections Introduction to Scope, Our Solutions, Proposal, Terms (Zoho Writer template structure) or the client template; commercial summary from the Quote; generate the quote pack without sending it and file the PDF.
9. **Gate G4.**

## Partner-issued proposals
- Two linked documents: Scope's quote to the partner (Draft Quote at partner prices, internal to Scope and the partner) and the end-customer proposal in the partner's name, on the partner's template, with end-customer prices the partner supplies (brief or partner costing spreadsheet).
- The agent never sets the partner's margin; QA blocks any Scope partner price in an end-customer document.

## Outputs (`06_proposal/`)
- `quote.json` (Quote ID, number, lines, totals as read back), quote PDF, `..._Proposal_vX.Y_<LANG>.docx`.

## Rules
- No manual price or discount entry; any discount beyond Partner_Discounts is a question to the approver.
- Withholding tax only when the brief or the country rule says so.
- Only a person moves a Quote past Draft, sets Primary_Quote or sends the pack.
