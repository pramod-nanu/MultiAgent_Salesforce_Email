"""Step 5.3: read the demo contacts from Salesforce. Plain Python, no AI.

Read-only: it only runs a SELECT query, the same login and query as
scripts/test_sf_login.py. Keys come from .env, never from code.

Run alone from the project root to check it:
    python crm/contacts.py
"""

import os

import requests
from dotenv import load_dotenv

API_VERSION = "v62.0"


def _login() -> tuple[str, str]:
    """Client Credentials login. Returns (access_token, instance_url)."""
    load_dotenv()
    domain = os.getenv("SF_DOMAIN", "").strip().removeprefix("https://").rstrip("/")
    client_id = os.getenv("SF_CLIENT_ID", "").strip()
    client_secret = os.getenv("SF_CLIENT_SECRET", "").strip()
    if not (domain and client_id and client_secret):
        raise RuntimeError("Missing SF_DOMAIN / SF_CLIENT_ID / SF_CLIENT_SECRET in .env")
    resp = requests.post(
        f"https://{domain}/services/oauth2/token",
        data={"grant_type": "client_credentials",
              "client_id": client_id, "client_secret": client_secret},
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    return body["access_token"], body["instance_url"]


def fetch_contacts(limit: int = 5) -> list[dict]:
    """Return up to `limit` demo contacts in the format the email agent uses."""
    token, instance_url = _login()
    soql = ("SELECT Id, FirstName, LastName, Title, Email, Account.Name, "
            "Account.Industry FROM Contact WHERE Email LIKE '%@example.com' "
            f"ORDER BY LastName LIMIT {int(limit)}")
    resp = requests.get(
        f"{instance_url}/services/data/{API_VERSION}/query",
        headers={"Authorization": f"Bearer {token}"},
        params={"q": soql},
        timeout=30,
    )
    resp.raise_for_status()
    contacts = []
    for r in resp.json()["records"]:
        acct = r.get("Account") or {}
        contacts.append({
            "id": r["Id"],  # needed in Step 6 to attach the task
            "first_name": r["FirstName"],
            "last_name": r["LastName"],
            "title": r["Title"],
            "email": r["Email"],
            "company": acct.get("Name"),
            "industry": acct.get("Industry"),
        })
    return contacts


if __name__ == "__main__":
    for c in fetch_contacts():
        print(f"  - {c['first_name']} {c['last_name']} | {c['title']} | "
              f"{c['company']} | {c['industry']}")
