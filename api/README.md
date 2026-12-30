# Presales API (Azure Functions, Python), v0.1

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

Shared helpers in `shared/`: settings, Anthropic client, Entra caller identity, case table (Azure Table Storage),
brief validation, opening message, session summary. Tests in `tests/` run offline: `python -m pytest -q tests`.

Not in v0.1 (next): SharePoint sync (`sharepoint_sync.py`), feedback and case close, adapters (Claude MCP connector,
SharePoint flow, Zoho button), per-partner credentials.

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
| `PRESALES_SESSION_BUDGET_USD_CENTS` | Optional spend ceiling per case, in cents (for example `5000` = USD 50.00) |

## Deploy (Azure CLI, from WSL; replace the angle-bracket values)

```bash
RG=<resource-group>; LOC=<region>; ST=<storageaccount>; APP=<function-app>; KV=<key-vault>
az group create -n $RG -l $LOC
az storage account create -n $ST -g $RG -l $LOC --sku Standard_LRS
az functionapp create -n $APP -g $RG --storage-account $ST --consumption-plan-location $LOC \
  --runtime python --runtime-version 3.11 --functions-version 4 --os-type Linux
az keyvault create -n $KV -g $RG -l $LOC --enable-rbac-authorization true
az functionapp identity assign -n $APP -g $RG
# Grant the app's identity "Key Vault Secrets User" on $KV (portal: Key Vault > Access control)
read -rs K && az keyvault secret set --vault-name $KV --name anthropic-api-key --value "$K" >/dev/null && unset K
az functionapp config appsettings set -n $APP -g $RG --settings \
  "ANTHROPIC_API_KEY=@Microsoft.KeyVault(VaultName=$KV;SecretName=anthropic-api-key)" \
  PRESALES_AGENT_ID=agent_01MdoRgjdzG7hRWtgGUUnAaR PRESALES_ENVIRONMENT_ID=env_01NvDtvtsWEeqURwwrrtcUaF \
  PRESALES_VAULT_ID=vlt_011Ci7LCWdntwkqnfRqVPBVA PRESALES_LEARNINGS_STORE_ID=memstore_013UyU23bvKHh6j5SBQpChu4 \
  PRESALES_ALLOWED_USERS=<emails> PRESALES_APPROVERS=<emails> PRESALES_CASE_TABLE=presalescases
cd <repo> && scripts/sync_api_schema.sh && cd api && func azure functionapp publish $APP
```

Then:
1. Sign-in: Function App > Authentication > add Microsoft (Entra ID), your tenant only, unauthenticated requests return 401.
   Exclude `/internal/anthropic-webhook` from sign-in (auth settings v2 `globalValidation.excludedPaths`).
2. Webhook: register `https://<function-app>.azurewebsites.net/internal/anthropic-webhook` in the Claude Console
   (workspace `presales-agent`), events `session.status_idled`, `session.status_run_started`, `session.status_terminated`,
   `session.budget_reached`, `vault_credential.refresh_failed`; store the `whsec_` secret as `anthropic-webhook-signing-key`
   and add the `ANTHROPIC_WEBHOOK_SIGNING_KEY` Key Vault reference.
3. Smoke test: `GET /v1/cases/NOPE?code=<function key>` with a signed-in token returns 404 "Unknown case".

Note: routes have no `/api` prefix (`host.json` sets `routePrefix` to empty).
