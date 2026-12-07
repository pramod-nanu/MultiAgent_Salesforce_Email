"""Step 3.2 check: log in to Salesforce with the Client Credentials flow
and print the 5 contacts. Read-only: it only runs a SELECT query.

Run from the project root:
    python scripts/test_sf_login.py
"""

import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

domain = os.getenv("SF_DOMAIN", "").strip().removeprefix("https://").rstrip("/")
client_id = os.getenv("SF_CLIENT_ID", "").strip()
client_secret = os.getenv("SF_CLIENT_SECRET", "").strip()

missing = [n for n, v in [("SF_DOMAIN", domain), ("SF_CLIENT_ID", client_id),
                          ("SF_CLIENT_SECRET", client_secret)] if not v]
if missing:
    sys.exit(f"Missing in .env: {', '.join(missing)}")

# 1) Log in: trade Client ID + Secret for a short-lived access token.
resp = requests.post(
    f"https://{domain}/services/oauth2/token",
    data={
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    },
    timeout=30,
)
if resp.status_code != 200:
    sys.exit(f"Login FAILED ({resp.status_code}): {resp.text}")

token = resp.json()["access_token"]
instance_url = resp.json()["instance_url"]
print("Login OK")

# 2) Read contacts (SELECT only — nothing is changed in Salesforce).
soql = ("SELECT FirstName, LastName, Title, Account.Name, Account.Industry "
        "FROM Contact WHERE Email LIKE '%@example.com' ORDER BY LastName")
resp = requests.get(
    f"{instance_url}/services/data/v62.0/query",
    headers={"Authorization": f"Bearer {token}"},
    params={"q": soql},
    timeout=30,
)
if resp.status_code != 200:
    sys.exit(f"Query FAILED ({resp.status_code}): {resp.text}")

records = resp.json()["records"]
print(f"Found {len(records)} contacts:")
for r in records:
    acct = r.get("Account") or {}
    print(f"  - {r['FirstName']} {r['LastName']} | {r['Title']} | "
          f"{acct.get('Name')} | {acct.get('Industry')}")
