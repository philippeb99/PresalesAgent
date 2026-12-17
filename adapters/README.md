# Entry-point adapters (thin, no business logic)

| Adapter | Phase | Build |
| --- | --- | --- |
| Claude | 1 | "Scope Presales" plugin: remote MCP tools create_case, add_file, get_case, answer, approve (served by the Presales API) |
| SharePoint | 1 | "Presales Intake" list and form; Power Automate flow posts new items to /v1/cases; outputs land in the "Presales Cases" library; Teams or email notification |
| Zoho CRM | 2 | "Run Presales" button on Deals; Deluge function calls /v1/cases with crm_deal_id; writes status and links to Deal Notes. Script goes to the project's Deluge folder, one function per file |
| Documents | 2 | RFP drop in the intake library or a presales mailbox creates a case with a minimal brief |
| Channel partners | 3 | Same API with per-partner client credentials and partner-scoped cases |
