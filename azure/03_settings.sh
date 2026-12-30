#!/usr/bin/env bash
# Store the Claude API key in Key Vault (typed hidden) and set the Function App settings.
# Rerun any time to change settings. Press Enter at the key prompt to keep the stored key.
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"

read -rsp "Claude API key 'presales-api-prod' (hidden; Enter keeps the stored one): " K; echo
if [ -n "$K" ]; then
  case "$K" in sk-ant-*) ;; *) echo "That does not look like a Claude API key (sk-ant-...)."; exit 1 ;; esac
  umask 077; TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT
  printf '%s' "$K" > "$TMP"; unset K
  for i in 1 2 3 4 5 6 7 8; do
    if az keyvault secret set --vault-name "$KV" --name anthropic-api-key --file "$TMP" --encoding utf-8 -o none; then OK=1; break; fi
    echo "Waiting for your Key Vault role to take effect ($i/8)"; sleep 20
  done
  [ "${OK:-}" = 1 ] || { echo "Could not store the key. Wait a few minutes and rerun."; exit 1; }
  echo "Key stored in $KV"
fi
az keyvault secret show --vault-name "$KV" --name anthropic-api-key --query id -o none

az functionapp config appsettings set -n "$APP" -g "$RG" -o none --settings \
  "ANTHROPIC_API_KEY=@Microsoft.KeyVault(VaultName=$KV;SecretName=anthropic-api-key)" \
  "PRESALES_AGENT_ID=$AGENT_ID" "PRESALES_ENVIRONMENT_ID=$ENVIRONMENT_ID" \
  "PRESALES_VAULT_ID=$VAULT_ID" "PRESALES_LEARNINGS_STORE_ID=$LEARNINGS_STORE_ID" \
  "PRESALES_ALLOWED_USERS=$ALLOWED_USERS" "PRESALES_APPROVERS=$APPROVERS" \
  "PRESALES_CASE_TABLE=presalescases" "PRESALES_SESSION_BUDGET_USD_CENTS=$SESSION_BUDGET_USD_CENTS"
echo "DONE 03. Next: bash 04_deploy.sh"
