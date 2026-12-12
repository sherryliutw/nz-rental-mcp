#!/usr/bin/env bash
# One-time setup so GitHub Actions can deploy from main. Run setup.sh first. Safe to run again.
# No password is stored: Azure trusts sign-ins from this repo's main branch only.
# Needs the GitHub CLI, signed in (gh auth login).
# Usage: bash infra/azure/setup-github.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
source infra/azure/config.sh

repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
# Repos created after 15 July 2026 sign in with their numeric IDs: repo:owner@ID/name@ID:ref:...
subject=$(gh api "repos/$repo" --jq '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"')

echo "1/3 Identity $DEPLOY_IDENTITY, trusted for $subject"
az identity create -g "$RESOURCE_GROUP" -n "$DEPLOY_IDENTITY" --tags $TAGS -o none
az identity federated-credential create -g "$RESOURCE_GROUP" --identity-name "$DEPLOY_IDENTITY" \
  -n github-main --issuer https://token.actions.githubusercontent.com \
  --subject "$subject" --audiences api://AzureADTokenExchange -o none

echo "2/3 Allow it to change resources in $RESOURCE_GROUP only"
principal_id=$(az identity show -g "$RESOURCE_GROUP" -n "$DEPLOY_IDENTITY" --query principalId -o tsv)
az role assignment create --assignee-object-id "$principal_id" --assignee-principal-type ServicePrincipal \
  --role Contributor --scope "$(az group show -n "$RESOURCE_GROUP" --query id -o tsv)" -o none

echo "3/3 Repo secrets for the workflow (IDs, not passwords, but secrets are hidden in public logs)"
gh secret set AZURE_CLIENT_ID -R "$repo" \
  --body "$(az identity show -g "$RESOURCE_GROUP" -n "$DEPLOY_IDENTITY" --query clientId -o tsv)"
gh secret set AZURE_TENANT_ID -R "$repo" --body "$(az account show --query tenantId -o tsv)"
gh secret set AZURE_SUBSCRIPTION_ID -R "$repo" --body "$(az account show --query id -o tsv)"

echo "Done. The next push to main deploys."
