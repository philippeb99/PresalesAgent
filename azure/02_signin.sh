#!/usr/bin/env bash
# Entra ID sign-in for the API: app registration (Scope tenant only) and Function App authentication.
# Calls without a valid Scope sign-in get 401. Excluded: the Anthropic webhook (signature checked in code) and the
# Claude connector paths (Scope sign-in checked in code, because Claude needs its own 401 format).
# Run before 04_deploy.sh, so the code is never online without sign-in. Safe to rerun.
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"
AZ_CLI_ID="04b07795-8ddb-461a-bbee-02f9e1bf7b46"   # Microsoft Azure CLI (used for your own test calls)
GRAPH="https://graph.microsoft.com/v1.0"
TENANT_ID=$(az account show --query tenantId -o tsv)

COUNT=$(az ad app list --filter "displayName eq '$ENTRA_APP_NAME'" --query "length(@)" -o tsv)
[ "$COUNT" -le 1 ] || { echo "More than one app registration is named '$ENTRA_APP_NAME'. Remove the extras first."; exit 1; }
if [ "$COUNT" = "0" ]; then
  az ad app create --display-name "$ENTRA_APP_NAME" --sign-in-audience AzureADMyOrg -o none
  sleep 15
fi
CLIENT_ID=$(az ad app list --filter "displayName eq '$ENTRA_APP_NAME'" --query "[0].appId" -o tsv)
OBJECT_ID=$(az ad app list --filter "displayName eq '$ENTRA_APP_NAME'" --query "[0].id" -o tsv)
[ -n "$CLIENT_ID" ] || { echo "The app registration is not visible yet. Wait a minute and rerun."; exit 1; }
echo "App registration: $CLIENT_ID"

SCOPE_ID=$(az ad app show --id "$CLIENT_ID" --query "api.oauth2PermissionScopes[?value=='user_impersonation'].id | [0]" -o tsv)
if [ -z "$SCOPE_ID" ]; then
  SCOPE_ID=$(python3 -c "import uuid;print(uuid.uuid4())")
  az rest --method PATCH --url "$GRAPH/applications/$OBJECT_ID" --headers "Content-Type=application/json" --body "{
    \"identifierUris\": [\"api://$CLIENT_ID\"],
    \"optionalClaims\": {\"accessToken\": [{\"name\": \"email\"}, {\"name\": \"upn\"}]},
    \"api\": {\"requestedAccessTokenVersion\": 2, \"oauth2PermissionScopes\": [{
      \"id\": \"$SCOPE_ID\", \"value\": \"user_impersonation\", \"type\": \"User\", \"isEnabled\": true,
      \"adminConsentDisplayName\": \"Use the Scope Presales API\",
      \"adminConsentDescription\": \"Submit and follow presales cases as the signed-in user\",
      \"userConsentDisplayName\": \"Use the Scope Presales API\",
      \"userConsentDescription\": \"Submit and follow presales cases as you\"}]}}"
  sleep 10
fi
# The Claude connector registration (07_connector.sh), when it exists
CONNECTOR_ID=$(az ad app list --filter "displayName eq '$CONNECTOR_APP_NAME'" --query "[0].appId" -o tsv)
PREAUTH="{\"appId\": \"$AZ_CLI_ID\", \"delegatedPermissionIds\": [\"$SCOPE_ID\"]}"; ALLOWED="\"$CLIENT_ID\", \"$AZ_CLI_ID\""
if [ -n "$CONNECTOR_ID" ]; then
  PREAUTH="$PREAUTH, {\"appId\": \"$CONNECTOR_ID\", \"delegatedPermissionIds\": [\"$SCOPE_ID\"]}"
  ALLOWED="$ALLOWED, \"$CONNECTOR_ID\""
fi
az rest --method PATCH --url "$GRAPH/applications/$OBJECT_ID" --headers "Content-Type=application/json" --body "{
  \"api\": {\"preAuthorizedApplications\": [$PREAUTH]}}"
az ad sp show --id "$CLIENT_ID" -o none 2>/dev/null || az ad sp create --id "$CLIENT_ID" -o none

az rest --method PUT \
  --url "https://management.azure.com/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG/providers/Microsoft.Web/sites/$APP/config/authsettingsV2?api-version=2022-09-01" \
  --headers "Content-Type=application/json" -o none --body "{\"properties\": {
    \"platform\": {\"enabled\": true},
    \"globalValidation\": {\"requireAuthentication\": true, \"unauthenticatedClientAction\": \"Return401\",
      \"excludedPaths\": [\"/internal/anthropic-webhook\", \"/mcp\", \"/dl\", \"/oauth/authorize\", \"/oauth/token\",
        \"/.well-known/oauth-protected-resource\", \"/.well-known/oauth-protected-resource/mcp\",
        \"/.well-known/oauth-authorization-server\"]},
    \"identityProviders\": {\"azureActiveDirectory\": {\"enabled\": true,
      \"registration\": {\"openIdIssuer\": \"https://login.microsoftonline.com/$TENANT_ID/v2.0\", \"clientId\": \"$CLIENT_ID\"},
      \"validation\": {\"allowedAudiences\": [\"$CLIENT_ID\", \"api://$CLIENT_ID\"],
        \"defaultAuthorizationPolicy\": {\"allowedApplications\": [$ALLOWED]}}}},
    \"login\": {\"tokenStore\": {\"enabled\": false}}}}"
echo "Sign-in required on $APP"
echo "DONE 02. Next: bash 03_settings.sh"
