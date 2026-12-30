# Presales API (Azure Functions, Python), v0.2

One front door for every entry point (Claude connector, SharePoint form, Zoho CRM button). It holds the
Anthropic key, creates and tracks cases, forwards answers and approvals, and returns outputs.
One function per file; `function_app.py` only registers them.

## Endpoints (all need the function key and an Entra ID signed-in caller, except the webhook)

| File | Method and route | What it does |
| --- | --- | --- |
| `create_case.py` | POST `/v1/cases` | Body `{brief, files[], channel}`. Validates the brief (schema), creates the case memory store, uploads files, starts the session with the learnings store (read-only) and the case store (read-write), sends the opening message, records the case. Returns `case_id`, `session_id` |
| `post_answers.py` | POST `/v1/cases/{case_id}/answers` | Body `{text}`. Sends the caller's answer to the agent, prefixed with who sent it |
| `post_approval.py` | POST `/v1/cases/{case_id}/approvals/{gate}` | Gate `G1`..`G6b`: body `{decision: approve, approve_with_changes or reject, comment}`. Gate `tool`: body `{tool_use_id, result: allow or deny}`. Approvers only |
| `get_case.py` | GET `/v1/cases/{case_id}` | State (`running`, `waiting_reply`, `waiting_approval`, `budget_reached`, `ended`), the agent's latest message, pending tool approvals, gate decisions |
| `list_artifacts.py` | GET `/v1/cases/{case_id}/artifacts` | Files the agent wrote, with their folder paths |
| `download_artifact.py` | GET `/v1/cases/{case_id}/artifacts/{file_id}` | Downloads one file (only files of that case) |
| `anthropic_webhook.py` | POST `/internal/anthropic-webhook` | Verifies the signature, de-duplicates, updates the case status. No function key; must be excluded from Entra sign-in |
| `list_cases.py` | GET `/v1/cases` | The 20 most recent cases |

## Claude connector

| File | Route | What it does |
| --- | --- | --- |
| `mcp_server.py` | `/mcp` | MCP server (tools in `shared/mcp_tools.py`). Checks the Entra token itself (`shared/entra_token.py`): signature, tenant, audience, expiry, connector app, scope, then the pilot user list |
| `oauth_resource_metadata.py`, `oauth_metadata.py` | `/.well-known/...` | Tell Claude where to sign in |
| `oauth_authorize.py`, `oauth_token.py` | `/oauth/...` | Sign-in relay to Microsoft. Drops the `resource` parameter, which Entra refuses for an azurewebsites.net address (AADSTS9010010). Stores nothing |
| `download_link.py` | `/dl` | One output file through a signed 15-minute link |

These paths are outside App Service sign-in and carry their own checks. A custom Scope domain could replace the relay later.

Shared helpers in `shared/`: settings, Anthropic client, Entra caller identity, case table (Azure Table Storage),
brief validation, opening message, session summary. Tests in `tests/` run offline: `python -m pytest -q tests`.

Next: SharePoint sync (`sharepoint_sync.py`), feedback and case close, adapters (SharePoint flow, Zoho button), per-partner credentials.

## App settings

| Setting | Value |
| --- | --- |
| `ANTHROPIC_API_KEY` | Key Vault reference to `anthropic-api-key` (the `presales-api-prod` key) |
| `ANTHROPIC_WEBHOOK_SIGNING_KEY` | Key Vault reference to `anthropic-webhook-signing-key` (`whsec_...`) |
| `PRESALES_AGENT_ID` | `agent_01MdoRgjdzG7hRWtgGUUnAaR` |
| `PRESALES_ENVIRONMENT_ID` | `env_01NvDtvtsWEeqURwwrrtcUaF` |
| `PRESALES_VAULT_ID` | `vlt_011Ci7LCWdntwkqnfRqVPBVA` |
| `PRESALES_LEARNINGS_STORE_ID` | `memstore_013UyU23bvKHh6j5SBQpChu4` |
| `PRESALES_ALLOWED_USERS` | Comma-separated emails allowed to submit and read cases |
| `PRESALES_APPROVERS` | Comma-separated emails allowed to approve gates and tools |
| `PRESALES_CASE_TABLE` | `presalescases` |
| `PRESALES_BASE_URL`, `PRESALES_TENANT_ID`, `PRESALES_API_CLIENT_ID`, `PRESALES_CONNECTOR_CLIENT_ID`, `PRESALES_LINK_KEY` | Claude connector; set by `07_connector.sh` |
| `PRESALES_SESSION_BUDGET_USD_CENTS` | Optional spend ceiling per case, in cents (for example `5000` = USD 50.00) |

## Deploy (Azure Cloud Shell, Bash)

Scripts in `azure/`, run in order; values in `azure/config.env` (no secrets). All are safe to rerun.

| Script | What it does |
| --- | --- |
| `01_provision.sh` | Resource group, storage, Function App (Flex Consumption), Key Vault, roles |
| `02_signin.sh` | Entra app registration and sign-in (webhook and connector paths excluded) |
| `03_settings.sh` | Claude API key into Key Vault (hidden prompt), app settings |
| `04_deploy.sh` | Packages and deploys `api/`; refuses if sign-in is off |
| `05_check.sh` | Checks the deployment; starts no case |
| `06_webhook_secret.sh` | Stores the webhook signing secret after the Console registration |
| `07_connector.sh` | Connector registration, client secret (Key Vault), settings, sign-in rules; then rerun 04 and 05 |
| `08_connector_details.sh` | Shows the values to type in Claude when adding the connector |

Webhook: register `https://<address from 05>/internal/anthropic-webhook` in the Claude Console (workspace `presales-agent`),
events `session.status_idled`, `session.status_run_started`, `session.status_terminated`, `session.budget_reached`,
`vault_credential.refresh_failed`; then run `06_webhook_secret.sh`.

Note: routes have no `/api` prefix (`host.json` sets `routePrefix` to empty).
