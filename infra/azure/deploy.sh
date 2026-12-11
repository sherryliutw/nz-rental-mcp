#!/usr/bin/env bash
# uat:  build the image from the current commit in the registry, then deploy it to nz-rental-uat.
# prod: deploy the exact image that nz-rental-uat is running to nz-rental-prod (no rebuild).
# Usage: bash infra/azure/deploy.sh uat|prod
set -euo pipefail
source "$(dirname "$0")/config.sh"
env=${1:?Usage: deploy.sh uat|prod}
app="nz-rental-$env"

case $env in
  uat)
    tag=$(git -C "$(dirname "$0")/../.." rev-parse --short HEAD)
    image="$REGISTRY.azurecr.io/$IMAGE_NAME:$tag"
    echo "Building $image in the registry (built in Azure, so it runs on Azure's x86 machines)"
    az acr build -g "$RESOURCE_GROUP" -r "$REGISTRY" -t "$IMAGE_NAME:$tag" "$(dirname "$0")/../.." -o none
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
  environment_id=$(az containerapp env show -g "$RESOURCE_GROUP" -n "$ENVIRONMENT" --query id -o tsv)
  spec=$(mktemp)
  cat > "$spec" <<YAML
location: $LOCATION
tags:
  project: nz-rental
  environment: $env
identity:
  type: UserAssigned
  userAssignedIdentities:
    $identity_id: {}
properties:
  environmentId: $environment_id
  configuration:
    ingress:
      external: true
      targetPort: 8000
      transport: auto
    registries:
      - server: $REGISTRY.azurecr.io
        identity: $identity_id
  template:
    containers:
      - name: nz-rental
        image: $image
        resources:
          cpu: 0.5
          memory: 1Gi
        volumeMounts:
          - volumeName: rent-data
            mountPath: /mnt/data
    scale:
      minReplicas: 0
      maxReplicas: 1
    volumes:
      - name: rent-data
        storageType: AzureFile
        storageName: rent-data-$env
        mountOptions: dir_mode=0755,file_mode=0644
YAML
  az containerapp create -g "$RESOURCE_GROUP" -n "$app" --yaml "$spec" -o none
  rm "$spec"
fi

fqdn=$(az containerapp show -g "$RESOURCE_GROUP" -n "$app" --query properties.configuration.ingress.fqdn -o tsv)
echo "$app is running $image"
echo "MCP URL: https://$fqdn/mcp"
