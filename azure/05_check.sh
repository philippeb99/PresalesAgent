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
expect "7 functions registered" "7" "$N"
expect "Case endpoint refuses callers who are not signed in" "401" \
  "$(curl -s -m 60 -o /dev/null -w '%{http_code}' "https://$HOST/v1/cases/NOPE")"
# 503 = running, signing secret not set yet; 400 = secret set, unsigned call refused
expect "Webhook endpoint runs and refuses unsigned calls" "503 400" \
  "$(curl -s -m 60 -o /dev/null -w '%{http_code}' -X POST -d '{}' "https://$HOST/internal/anthropic-webhook")"
echo "Key Vault reference status:"
az rest --method GET -o table --query "value[].{Setting:name, Status:properties.status}" \
  --url "https://management.azure.com/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG/providers/Microsoft.Web/sites/$APP/config/configreferences/appsettings?api-version=2022-09-01"
[ $fail = 0 ] && echo "ALL CHECKS PASSED" || echo "SOME CHECKS FAILED: paste this output to Claude"
