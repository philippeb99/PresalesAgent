#!/usr/bin/env bash
# After registering the webhook in the Claude Console: store its signing secret (typed hidden).
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"
read -rsp "Webhook signing secret (whsec_..., hidden): " S; echo
case "$S" in whsec_*) ;; *) echo "That does not look like a signing secret (whsec_...)."; exit 1 ;; esac
umask 077; TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT
printf '%s' "$S" > "$TMP"; unset S
az keyvault secret set --vault-name "$KV" --name anthropic-webhook-signing-key --file "$TMP" --encoding utf-8 -o none
az functionapp config appsettings set -n "$APP" -g "$RG" -o none --settings \
  "ANTHROPIC_WEBHOOK_SIGNING_KEY=@Microsoft.KeyVault(VaultName=$KV;SecretName=anthropic-webhook-signing-key)"
echo "DONE 06. Run bash 05_check.sh again: the webhook line should now show 400."
