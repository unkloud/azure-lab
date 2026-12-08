#!/bin/sh
# Temporary diagnostic: decode the access token to show which identity az is using.
az account get-access-token --scope https://api.fabric.microsoft.com/.default -o json > /tmp/fab-tok.json
python3 - <<'EOF'
import json, base64
tok = json.load(open('/tmp/fab-tok.json'))['accessToken']
payload = tok.split('.')[1]
payload += '=' * (-len(payload) % 4)
claims = json.loads(base64.urlsafe_b64decode(payload))
for k in ('upn', 'preferred_username', 'email', 'unique_name', 'tid', 'oid',
          'iss', 'aud', 'scp', 'roles', 'app_displayname', 'given_name', 'family_name'):
    if k in claims:
        print(f'{k} = {claims[k]}')
EOF