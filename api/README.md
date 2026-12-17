# Presales API (Azure Functions), Phase 1

One function per file. Endpoints from the approved design:

| Function file | Method and route | Purpose |
| --- | --- | --- |
| `create_case.py` | POST /v1/cases | Validate the brief against `schemas/sales_case_brief.schema.json`; create the SharePoint case folder; return case_id |
| `add_file.py` | POST /v1/cases/{id}/files | Store an attachment in the case folder; upload to the session via the Files API |
| `start_run.py` | POST /v1/cases/{id}/runs | Create a Managed Agents session (agent, environment, repo mount, memory stores, vault IDs, budget); send the brief as the first event |
| `get_case.py` | GET /v1/cases/{id} | Status from `state.json` |
| `post_answers.py` | POST /v1/cases/{id}/answers | Forward answers as a user event |
| `post_approval.py` | POST /v1/cases/{id}/approvals/{gate} | Check approver role; record decision; forward to the session |
| `list_artifacts.py` | GET /v1/cases/{id}/artifacts | Files, CRM Quote ID, video link |
| `post_feedback.py` | POST /v1/cases/{id}/feedback | Outcome and final versions for case-close-and-learn |
| `anthropic_webhook.py` | POST /internal/anthropic-webhook | Verify signature; on session.status_idled fetch the session and route questions or approvals; on budget_reached or terminated update the case |
| `sharepoint_sync.py` | Internal | Copies case input files from SharePoint into the session at start, and files the agent's outputs back to the case folder (Microsoft Graph, app registration). Replaces an MCP server for the pilot |

Shared settings in Azure Key Vault: Anthropic API key, webhook signing key (`anthropic-webhook-signing-key`), Graph app registration for SharePoint, vault IDs. Sign-in: Microsoft Entra ID for staff; client credentials per partner (phase 3); function key for the Zoho button.
