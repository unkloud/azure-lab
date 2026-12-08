#!/bin/sh
# Temporary diagnostic: tenants/subscriptions visible to this identity + Fabric capacities.
echo "== subscriptions across all tenants =="
az account list --all-tenants -o table 2>&1

echo ""
echo "== Fabric capacities visible to this identity =="
TOKEN=$(az account get-access-token --scope https://api.fabric.microsoft.com/.default --query accessToken -o tsv)
curl -s -H "Authorization: Bearer $TOKEN" https://api.fabric.microsoft.com/v1/capacities