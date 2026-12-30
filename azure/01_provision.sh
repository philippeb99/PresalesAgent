#!/usr/bin/env bash
# Create the Azure resources: resource group, storage, Function App (Flex Consumption), Key Vault, roles.
# Safe to rerun: anything that already exists is kept.
set -euo pipefail
cd "$(dirname "$0")"; . ./config.env
az account set --subscription "$SUBSCRIPTION_ID"

echo "1/6 Resource providers (can take a few minutes on a new subscription)"
for p in Microsoft.Web Microsoft.App Microsoft.Storage Microsoft.KeyVault Microsoft.Insights Microsoft.OperationalInsights; do
  az provider register --namespace "$p" --wait -o none; echo "  $p"
done

echo "2/6 Resource group $RG"
az group create -n "$RG" -l "$LOCATION" -o none

echo "3/6 Storage account $STORAGE"
az storage account show -n "$STORAGE" -g "$RG" -o none 2>/dev/null || \
  az storage account create -n "$STORAGE" -g "$RG" -l "$LOCATION" --sku Standard_LRS \
    --allow-blob-public-access false --min-tls-version TLS1_2 -o none

echo "4/6 Function App $APP"
az functionapp show -n "$APP" -g "$RG" -o none 2>/dev/null || \
  az functionapp create -n "$APP" -g "$RG" --storage-account "$STORAGE" \
    --flexconsumption-location "$LOCATION" --runtime python --runtime-version "$PYTHON_VERSION" -o none
az functionapp identity assign -n "$APP" -g "$RG" -o none

echo "5/6 Key Vault $KV"
az keyvault show -n "$KV" -g "$RG" -o none 2>/dev/null || \
  az keyvault create -n "$KV" -g "$RG" -l "$LOCATION" --enable-rbac-authorization true -o none

echo "6/6 Key Vault roles"
KV_ID=$(az keyvault show -n "$KV" -g "$RG" --query id -o tsv)
APP_PRINCIPAL=$(az functionapp identity show -n "$APP" -g "$RG" --query principalId -o tsv)
MY_ID=$(az ad signed-in-user show --query id -o tsv)
grant() {  # object id, principal type, role (retries: a new identity takes time to appear)
  for i in 1 2 3 4 5 6; do
    if az role assignment create --assignee-object-id "$1" --assignee-principal-type "$2" \
         --role "$3" --scope "$KV_ID" -o none; then echo "  $3 granted"; return 0; fi
    echo "  waiting for the identity to appear ($i/6)"; sleep 15
  done
  return 1
}
grant "$APP_PRINCIPAL" ServicePrincipal "Key Vault Secrets User"
grant "$MY_ID" User "Key Vault Secrets Officer"
echo "DONE 01. Next: bash 02_signin.sh"
