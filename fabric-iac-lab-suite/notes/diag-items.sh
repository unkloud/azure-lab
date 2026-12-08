#!/bin/sh
# Temporary diagnostic: for the CURRENTLY logged-in az identity, show
# workspaces, their items, and Fabric capacities. Re-run after `az login`
# to verify which account owns the lab environment.
echo "== who am I =="
az account get-access-token --scope https://api.fabric.microsoft.com/.default -o json > /tmp/fab-tok.json
python3 - <<'EOF'
import json, base64
tok = json.load(open('/tmp/fab-tok.json'))['accessToken']
payload = tok.split('.')[1]
payload += '=' * (-len(payload) % 4)
claims = json.loads(base64.urlsafe_b64decode(payload))
for k in ('upn', 'preferred_username', 'email', 'unique_name', 'tid', 'oid'):
    if k in claims:
        print(f'{k} = {claims[k]}')
EOF

TOKEN=$(python3 -c "import json; print(json.load(open('/tmp/fab-tok.json'))['accessToken'])")

echo ""
echo "== workspaces =="
WS=$(curl -s -H "Authorization: Bearer $TOKEN" https://api.fabric.microsoft.com/v1/workspaces)
echo "$WS"

echo ""
echo "== items per workspace =="
echo "$WS" | python3 -c '
import json, sys
for w in json.load(sys.stdin)["value"]:
    print(w["id"], w["displayName"], w.get("type"))
' | while read -r wid wname wtype; do
    echo "--- $wname ($wid) [$wtype]"
    curl -s -H "Authorization: Bearer $TOKEN" \
      "https://api.fabric.microsoft.com/v1/workspaces/$wid/items"
    echo ""
done

echo ""
echo "== capacities =="
curl -s -H "Authorization: Bearer $TOKEN" https://api.fabric.microsoft.com/v1/capacities