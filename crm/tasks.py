"""Step 6.2: the ONLY Salesforce write in this project - creating a Task.

There is deliberately no update or delete code here, so this file cannot
change or remove anything that already exists in Salesforce.
"""

import requests

from .contacts import API_VERSION, _login


class SalesforceSession:
    def __init__(self):
        self.token, self.instance_url = _login()
        self.base = f"{self.instance_url}/services/data/{API_VERSION}"
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def find_contact_id(self, email: str) -> str | None:
        """Read-only: the Contact Id for an email, or None if not found."""
        safe = email.replace("\\", "\\\\").replace("'", "\\'")
        resp = requests.get(
            f"{self.base}/query", headers=self.headers, timeout=30,
            params={"q": f"SELECT Id FROM Contact WHERE Email = '{safe}' LIMIT 1"},
        )
        resp.raise_for_status()
        records = resp.json()["records"]
        return records[0]["Id"] if records else None

    def create_task(self, contact_id: str, subject: str, description: str) -> str:
        """Create one Task on the contact. Returns the new Task Id."""
        resp = requests.post(
            f"{self.base}/sobjects/Task", headers=self.headers, timeout=30,
            json={
                "WhoId": contact_id,
                "Subject": subject[:255],  # Salesforce limit for Subject
                "Description": description,
                "Status": "Not Started",
                "Priority": "Normal",
            },
        )
        if resp.status_code != 201:
            raise RuntimeError(f"Create Task failed ({resp.status_code}): {resp.text}")
        return resp.json()["id"]
