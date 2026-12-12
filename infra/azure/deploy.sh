#!/usr/bin/env bash
# uat:  build an image from the current commit and the rent files in Blob Storage, then deploy it
#       to nz-rental-uat. Uncommitted changes are not included.
# prod: deploy the exact image that nz-rental-uat is running to nz-rental-prod (no rebuild).
# Usage: bash infra/azure/deploy.sh uat|prod
set -euo pipefail
source "$(dirname "$0")/config.sh"
env=${1:?Usage: deploy.sh uat|prod}
app="nz-rental-$env"

case $env in
  uat)
    repo="$(dirname "$0")/../.."
    # The time is in the tag because new rent files change the image without a new commit.
    tag="$(git -C "$repo" rev-parse --short HEAD)-$(date -u +%Y%m%d%H%M%S)"
    image="$REGISTRY.azurecr.io/$IMAGE_NAME:$tag"
    build=$(mktemp -d)
    trap 'rm -rf "$build"' EXIT
    git -C "$repo" archive HEAD | tar -x -C "$build"
    mkdir "$build/data"
    key=$(az storage account keys list -g "$RESOURCE_GROUP" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)
    az storage blob download-batch --account-name "$STORAGE_ACCOUNT" --account-key "$key" \
      --source "$DATA_CONTAINER" --destination "$build/data" --pattern "*.csv" -o none
    # Stop here if either rent file is missing.
    ls "$build"/data/detailed-monthly-tla-tenancy-*.csv "$build"/data/detailed-quarterly-tenancy-*.csv
    echo "Building $image in the registry (built in Azure, so it runs on Azure's x86 machines)"
    az acr build -g "$RESOURCE_GROUP" -r "$REGISTRY" -t "$IMAGE_NAME:$tag" "$build" -o none
    ;;
  prod)
    image=$(az containerapp show -g "$RESOURCE_GROUP" -n nz-rental-uat --query "properties.template.containers[0].image" -o tsv)
    echo "Promoting the image UAT is running: $image"
    ;;
  *) echo "Environment must be uat or prod"; exit 1 ;;
esac

if az containerapp show -g "$RESOURCE_GROUP" -n "$app" -o none 2>/dev/null; then
  az containerapp update -g "$RESOURCE_GROUP" -n "$app" --image "$image" -o none
else
  identity_id=$(az identity show -g "$RESOURCE_GROUP" -n "$IDENTITY" --query id -o tsv)
  az containerapp create -g "$RESOURCE_GROUP" -n "$app" --environment "$ENVIRONMENT" --image "$image" \
    --user-assigned "$identity_id" --registry-server "$REGISTRY.azurecr.io" --registry-identity "$identity_id" \
    --ingress external --target-port 8000 --min-replicas 0 --max-replicas 1 \
    --cpu 0.5 --memory 1Gi --tags $TAGS environment="$env" -o none
fi

fqdn=$(az containerapp show -g "$RESOURCE_GROUP" -n "$app" --query properties.configuration.ingress.fqdn -o tsv)
echo "$app is running $image"
echo "MCP URL: https://$fqdn/mcp"
