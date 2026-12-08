#!/bin/sh
# Temporary diagnostic: check az identity and probe the Fabric API directly.
echo "== az account show =="
az account show -o json --query '{name: name, id: id, tenantId: tenantId, user: user.userPrincipalName}'

echo ""
echo "== workspaces visible to this identity (Fabric API) =="
TOKEN=$(az account get-access-token --scope https://api.fabric.microsoft.com/.default --query accessToken -o tsv)
curl -s -H "Authorization: Bearer $TOKEN" https://api.fabric.microsoft.com/v1/workspaces

echo ""
echo ""
echo "== specific workspace from tfvars =="
WORKSPACE_ID=$(sed -n 's/workspace_id[[:space:]]*=[[:space:]]*"\([^"]*\)"/\1/p' ../terraform/terraform.tfvars)
curl -s -H "Authorization: Bearer $TOKEN" "https://api.fabric.microsoft.com/v1/workspaces/${WORKSPACE_ID}"