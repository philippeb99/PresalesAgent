#!/usr/bin/env bash
# Show what to type in Claude when adding the connector. The last line is a password: do not paste it in a chat.
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"
HOST=$(az functionapp show -n "$APP" -g "$RG" --query "properties.defaultHostName || defaultHostName" -o tsv)
echo "Name:                Scope Presales"
echo "MCP server URL:      https://$HOST/mcp"
echo "OAuth client ID:     $(az ad app list --filter "displayName eq '$CONNECTOR_APP_NAME'" --query "[0].appId" -o tsv)"
read -rp "Press Enter to show the OAuth client secret (then type 'clear' when done): " _
az keyvault secret show --vault-name "$KV" --name connector-client-secret --query value -o tsv
