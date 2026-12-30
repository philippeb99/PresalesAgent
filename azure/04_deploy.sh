#!/usr/bin/env bash
# Package api/ (with the brief schema) and deploy it. Azure installs the Python packages. Rerun to update.
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"

AUTH=$(az rest --method GET --query "properties.globalValidation.requireAuthentication" -o tsv \
  --url "https://management.azure.com/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG/providers/Microsoft.Web/sites/$APP/config/authsettingsV2?api-version=2022-09-01")
[ "$AUTH" = "true" ] || { echo "Sign-in is not enabled on $APP. Run 02_signin.sh first."; exit 1; }

ZIP="$(mktemp -d)/presales-api.zip"
python3 package_api.py "$ZIP"
az functionapp deployment source config-zip -n "$APP" -g "$RG" --src "$ZIP" --build-remote true -o none
echo "DONE 04. Next: bash 05_check.sh"
