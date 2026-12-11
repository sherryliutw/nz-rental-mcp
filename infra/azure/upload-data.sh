#!/usr/bin/env bash
# Upload the rent files in data/ to one environment's file share.
# Usage: bash infra/azure/upload-data.sh uat|prod
set -euo pipefail
source "$(dirname "$0")/config.sh"
env=${1:?Usage: upload-data.sh uat|prod}
[[ $env == uat || $env == prod ]] || { echo "Environment must be uat or prod"; exit 1; }

key=$(az storage account keys list -g "$RESOURCE_GROUP" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)
az storage file upload-batch --account-name "$STORAGE_ACCOUNT" --account-key "$key" \
  --destination "rent-data-$env" --source "$(dirname "$0")/../../data" --pattern "*.csv" -o none
echo "Files now in rent-data-$env:"
az storage file list --account-name "$STORAGE_ACCOUNT" --account-key "$key" --share-name "rent-data-$env" \
  --query "[].name" -o tsv
echo "The server reads new files after a restart: az containerapp revision restart, or the next deploy."
