# Names and settings shared by the Azure scripts. Registry and storage account names
# must be unique across all of Azure, hence the suffix.
SUBSCRIPTION="Azure for Students"
LOCATION=australiaeast
RESOURCE_GROUP=rg-nz-rental
SUFFIX=98t9h
REGISTRY=crnzrental$SUFFIX
STORAGE_ACCOUNT=stnzrental$SUFFIX
LOG_WORKSPACE=log-nz-rental
ENVIRONMENT=cae-nz-rental
IDENTITY=id-nz-rental-pull
DEPLOY_IDENTITY=id-nz-rental-deploy
IMAGE_NAME=nz-rental
DATA_CONTAINER=rent-data
TAGS="project=nz-rental"

# Every script works in this subscription only, whatever the Azure CLI default is.
az account set --subscription "$SUBSCRIPTION"
echo "Subscription: $(az account show --query name -o tsv)"
