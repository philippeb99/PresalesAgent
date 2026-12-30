#!/usr/bin/env bash
# Claude connector: its own Entra registration, client secret (Key Vault only), app settings and sign-in rules.
# Safe to rerun. "bash 07_connector.sh --renew" makes a new client secret (then re-add the connector in Claude).
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"
GRAPH="https://graph.microsoft.com/v1.0"
OFFLINE_ACCESS_ID="7427e0e9-2fba-42fe-b0c0-848c9e6a8182"   # Microsoft Graph: stay signed in
TENANT_ID=$(az account show --query tenantId -o tsv)
API_ID=$(az ad app list --filter "displayName eq '$ENTRA_APP_NAME'" --query "[0].appId" -o tsv)
[ -n "$API_ID" ] || { echo "Run 02_signin.sh first."; exit 1; }
SCOPE_ID=$(az ad app show --id "$API_ID" --query "api.oauth2PermissionScopes[?value=='user_impersonation'].id | [0]" -o tsv)
HOST=$(az functionapp show -n "$APP" -g "$RG" --query "properties.defaultHostName || defaultHostName" -o tsv)

COUNT=$(az ad app list --filter "displayName eq '$CONNECTOR_APP_NAME'" --query "length(@)" -o tsv)
[ "$COUNT" -le 1 ] || { echo "More than one app registration is named '$CONNECTOR_APP_NAME'. Remove the extras first."; exit 1; }
if [ "$COUNT" = "0" ]; then
  az ad app create --display-name "$CONNECTOR_APP_NAME" --sign-in-audience AzureADMyOrg -o none
  sleep 15
fi
CONNECTOR_ID=$(az ad app list --filter "displayName eq '$CONNECTOR_APP_NAME'" --query "[0].appId" -o tsv)
OBJECT_ID=$(az ad app list --filter "displayName eq '$CONNECTOR_APP_NAME'" --query "[0].id" -o tsv)
[ -n "$CONNECTOR_ID" ] || { echo "The app registration is not visible yet. Wait a minute and rerun."; exit 1; }
echo "Connector registration: $CONNECTOR_ID"
az rest --method PATCH --url "$GRAPH/applications/$OBJECT_ID" --headers "Content-Type=application/json" --body "{
  \"web\": {\"redirectUris\": [\"https://claude.ai/api/mcp/auth_callback\"]},
  \"requiredResourceAccess\": [
    {\"resourceAppId\": \"$API_ID\", \"resourceAccess\": [{\"id\": \"$SCOPE_ID\", \"type\": \"Scope\"}]},
    {\"resourceAppId\": \"00000003-0000-0000-c000-000000000000\", \"resourceAccess\": [{\"id\": \"$OFFLINE_ACCESS_ID\", \"type\": \"Scope\"}]}]}"
az ad sp show --id "$CONNECTOR_ID" -o none 2>/dev/null || az ad sp create --id "$CONNECTOR_ID" -o none

umask 077; TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT
has_secret() { [ -n "$(az keyvault secret list --vault-name "$KV" --query "[?name=='$1'].name | [0]" -o tsv)" ]; }
if [ "${1:-}" = "--renew" ] || ! has_secret connector-client-secret; then
  az ad app credential reset --id "$CONNECTOR_ID" --display-name claude-connector --years 1 \
    --query password -o tsv --only-show-errors | tr -d '\r\n' > "$TMP"
  [ -s "$TMP" ] || { echo "No client secret was returned."; exit 1; }
  az keyvault secret set --vault-name "$KV" --name connector-client-secret --file "$TMP" --encoding utf-8 -o none
  echo "Client secret stored in $KV (valid 1 year)"
fi
if ! has_secret download-link-key; then
  python3 -c "import secrets;print(secrets.token_urlsafe(48),end='')" > "$TMP"
  az keyvault secret set --vault-name "$KV" --name download-link-key --file "$TMP" --encoding utf-8 -o none
fi

az functionapp config appsettings set -n "$APP" -g "$RG" -o none --settings \
  "PRESALES_BASE_URL=https://$HOST" "PRESALES_TENANT_ID=$TENANT_ID" "PRESALES_API_CLIENT_ID=$API_ID" \
  "PRESALES_CONNECTOR_CLIENT_ID=$CONNECTOR_ID" \
  "PRESALES_LINK_KEY=@Microsoft.KeyVault(VaultName=$KV;SecretName=download-link-key)"
bash 02_signin.sh | grep -v "^DONE"
echo "DONE 07. Next: bash 04_deploy.sh, then bash 05_check.sh"
