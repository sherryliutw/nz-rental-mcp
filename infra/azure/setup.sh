#!/usr/bin/env bash
# One-time setup of the shared Azure resources. Safe to run again: existing resources are kept.
# Usage: bash infra/azure/setup.sh
set -euo pipefail
source "$(dirname "$0")/config.sh"

echo "1/7 Registering the resource providers this project uses"
for provider in Microsoft.App Microsoft.OperationalInsights Microsoft.ContainerRegistry Microsoft.Storage Microsoft.ManagedIdentity; do
  az provider register --namespace "$provider" --wait
done
# Express environments need the preview version of this extension (1.3.0b4 or later).
az extension add --name containerapp --upgrade --allow-preview true --only-show-errors

echo "2/7 Resource group $RESOURCE_GROUP in $LOCATION"
az group create -n "$RESOURCE_GROUP" -l "$LOCATION" --tags $TAGS -o none

echo "3/7 Container registry $REGISTRY (Basic)"
az acr create -g "$RESOURCE_GROUP" -n "$REGISTRY" --sku Basic --tags $TAGS -o none

echo "4/7 Identity $IDENTITY, allowed only to pull images from the registry"
az identity create -g "$RESOURCE_GROUP" -n "$IDENTITY" --tags $TAGS -o none
principal_id=$(az identity show -g "$RESOURCE_GROUP" -n "$IDENTITY" --query principalId -o tsv)
registry_id=$(az acr show -g "$RESOURCE_GROUP" -n "$REGISTRY" --query id -o tsv)
az role assignment create --assignee-object-id "$principal_id" --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$registry_id" -o none

echo "5/7 Storage account $STORAGE_ACCOUNT with a private blob container for the rent files"
az storage account create -g "$RESOURCE_GROUP" -n "$STORAGE_ACCOUNT" -l "$LOCATION" \
  --kind StorageV2 --sku Standard_LRS --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags $TAGS -o none
key=$(az storage account keys list -g "$RESOURCE_GROUP" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)
az storage container create --account-name "$STORAGE_ACCOUNT" --account-key "$key" \
  --name "$DATA_CONTAINER" --public-access off -o none

echo "6/7 Log Analytics workspace $LOG_WORKSPACE"
az monitor log-analytics workspace create -g "$RESOURCE_GROUP" -n "$LOG_WORKSPACE" -l "$LOCATION" \
  --retention-time 30 --tags $TAGS -o none
workspace_id=$(az monitor log-analytics workspace show -g "$RESOURCE_GROUP" -n "$LOG_WORKSPACE" --query customerId -o tsv)
workspace_key=$(az monitor log-analytics workspace get-shared-keys -g "$RESOURCE_GROUP" -n "$LOG_WORKSPACE" --query primarySharedKey -o tsv)

# Express is the only mode this subscription can create. It cannot mount Azure Files,
# which is why the rent files are built into the image.
echo "7/7 Container Apps environment $ENVIRONMENT (Express)"
az containerapp env create -g "$RESOURCE_GROUP" -n "$ENVIRONMENT" -l "$LOCATION" --environment-mode express \
  --logs-workspace-id "$workspace_id" --logs-workspace-key "$workspace_key" --tags $TAGS -o none

echo "Done. Next: bash infra/azure/upload-data.sh"
