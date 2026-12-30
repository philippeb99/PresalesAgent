#!/usr/bin/env bash
# Check the deployment without signing in and without starting a case (no Claude cost).
set -uo pipefail
cd "$(dirname "$0")" || exit 1; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"
HOST=$(az functionapp show -n "$APP" -g "$RG" --query "properties.defaultHostName || defaultHostName" -o tsv)
echo "Address: https://$HOST"; fail=0
expect() {  # label, wanted codes, actual
  case " $2 " in *" $3 "*) echo "PASS  $1 ($3)" ;; *) echo "FAIL  $1: got $3, wanted $2"; fail=1 ;; esac
}
N=$(az functionapp function list -n "$APP" -g "$RG" --query "length(@)" -o tsv)
expect "14 functions registered" "14" "$N"
expect "Case endpoint refuses callers who are not signed in" "401" \
  "$(curl -s -m 60 -o /dev/null -w '%{http_code}' "https://$HOST/v1/cases/NOPE")"
# 503 = running, signing secret not set yet; 400 = secret set, unsigned call refused
expect "Webhook endpoint runs and refuses unsigned calls" "503 400" \
  "$(curl -s -m 60 -o /dev/null -w '%{http_code}' -X POST -d '{}' "https://$HOST/internal/anthropic-webhook")"
code() { curl -s -m 60 -o /dev/null -w '%{http_code}' "$@"; }
expect "Connector refuses callers who are not signed in" "401" "$(code -X POST -d '{}' "https://$HOST/mcp")"
expect "Connector refuses a made-up token" "401" "$(code -X POST -H 'Authorization: Bearer x.y.z' -d '{}' "https://$HOST/mcp")"
expect "Connector tells Claude where to sign in" "1" \
  "$(curl -s -m 60 -D - -o /dev/null -X POST -d '{}' "https://$HOST/mcp" | grep -ic 'www-authenticate:.*resource_metadata=.*oauth-protected-resource/mcp')"
expect "Resource metadata" "200" "$(code "https://$HOST/.well-known/oauth-protected-resource/mcp")"
expect "Sign-in metadata" "200" "$(code "https://$HOST/.well-known/oauth-authorization-server")"
expect "Sign-in relay refuses unknown applications" "400" "$(code "https://$HOST/oauth/authorize?client_id=x")"
expect "Token relay refuses unknown applications" "401" "$(code -X POST -d 'client_id=x' "https://$HOST/oauth/token")"
expect "Download links refuse a missing signature" "403" "$(code "https://$HOST/dl")"
echo "Key Vault reference status:"
az rest --method GET -o table --query "value[].{Setting:name, Status:properties.status}" \
  --url "https://management.azure.com/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG/providers/Microsoft.Web/sites/$APP/config/configreferences/appsettings?api-version=2022-09-01"
[ $fail = 0 ] && echo "ALL CHECKS PASSED" || echo "SOME CHECKS FAILED: paste this output to Claude"
