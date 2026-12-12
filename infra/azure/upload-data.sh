#!/usr/bin/env bash
# Upload the rent files in data/ to Blob Storage. The next "deploy.sh uat" builds them into the image.
# Usage: bash infra/azure/upload-data.sh
set -euo pipefail
source "$(dirname "$0")/config.sh"

key=$(az storage account keys list -g "$RESOURCE_GROUP" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)
az storage blob upload-batch --account-name "$STORAGE_ACCOUNT" --account-key "$key" \
  --destination "$DATA_CONTAINER" --source "$(dirname "$0")/../../data" --pattern "*.csv" --overwrite -o none
echo "Files now in $DATA_CONTAINER:"
az storage blob list --account-name "$STORAGE_ACCOUNT" --account-key "$key" --container-name "$DATA_CONTAINER" \
  --query "[].name" -o tsv
echo "Next: bash infra/azure/deploy.sh uat"
