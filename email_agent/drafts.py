"""Step 5.2: turn the AI's emails into rows of drafts.csv.

Plain Python, no AI calls. The AI only returns article_number, subject and
body; this code adds the exact article link and the sign-off, then writes
one row per contact with an empty "approved" column for you to fill in.

Check it alone with made-up data (no AI, no Salesforce), from the project root:
    python email_agent/drafts.py
"""

import csv
from datetime import datetime
from pathlib import Path

SENDER_NAME = "Alexander the Great"
DRAFTS_PATH = Path(__file__).resolve().parent.parent / "drafts.csv"

COLUMNS = [
    "contact_name", "contact_email", "company", "industry",
    "article_title", "article_url", "industry_match",
    "subject", "body", "approved",
]


def finish_body(ai_body: str, article_url: str) -> str:
    """Add the exact link and the sign-off after the AI's text."""
    return (f"{ai_body.strip()}\n\nRead more: {article_url}\n\n"
            f"Best regards,\n{SENDER_NAME}")


def build_rows(ai_emails: list[dict], contacts: list[dict],
               news: list[dict]) -> list[dict]:
    """Join each AI email with its contact and article. Emails that point to
    an unknown contact or article number are dropped."""
    by_email = {c["email"].lower(): c for c in contacts}
    rows = []
    for e in ai_emails:
        contact = by_email.get(str(e.get("contact_email", "")).lower())
        n = e.get("article_number")
        if contact is None or not isinstance(n, int) or not 1 <= n <= len(news):
            continue
        article = news[n - 1]
        rows.append({
            "contact_name": f"{contact['first_name']} {contact['last_name']}",
            "contact_email": contact["email"],
            "company": contact["company"],
            "industry": contact["industry"],
            "article_title": article["title"],
            "article_url": article["url"],
            "industry_match": "yes" if e.get("industry_match") else "no",
            "subject": e["subject"].strip(),
            "body": finish_body(e["body"], article["url"]),
            "approved": "",
        })
    return rows


def clear_desk(path: Path = DRAFTS_PATH) -> str:
    """Step 7.1: run BEFORE making new drafts (before any AI call).

    - No old drafts file: nothing to do.
    - Old file has a "yes" row without a task_id: stop, those approvals
      still need Step 6 (python scripts/run_tasks.py).
    - Otherwise: move the old file to archive/drafts_<date-time>.csv.
      Nothing is ever deleted.
    """
    if not path.exists():
        return "No old drafts file."
    with path.open(newline="", encoding="utf-8") as f:
        waiting = [r["contact_name"] for r in csv.DictReader(f)
                   if (r.get("approved") or "").strip().lower() == "yes"
                   and not (r.get("task_id") or "").strip()]
    if waiting:
        raise RuntimeError(
            f"{path.name} has approved emails without a task yet: "
            f"{', '.join(waiting)}. Run python scripts/run_tasks.py first.")
    archive = path.parent / "archive"
    archive.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    target = archive / f"{path.stem}_{stamp}.csv"
    path.rename(target)
    return f"Moved old {path.name} to archive/{target.name}."


def write_drafts(rows: list[dict], path: Path = DRAFTS_PATH) -> Path:
    """Write drafts.csv. Refuses to overwrite a file where you have already
    typed yes/no, so your approvals are never lost by a second run."""
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            if any((r.get("approved") or "").strip() for r in csv.DictReader(f)):
                raise RuntimeError(
                    f"{path.name} already has approvals. Finish Step 6 with it, "
                    "or move it away, before writing new drafts.")
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


if __name__ == "__main__":
    # Made-up sample data only: checks the CSV format without any AI call.
    sample_contacts = [{"first_name": "Test", "last_name": "Person",
                        "title": "CFO", "email": "test@example.com",
                        "company": "Example Clinic", "industry": "Healthcare"}]
    sample_news = [{"source": "Example News", "title": "Example headline",
                    "url": "https://example.com/article", "industry": "Healthcare",
                    "summary": "Example summary."}]
    sample_ai = [{"contact_email": "test@example.com", "article_number": 1,
                  "industry_match": True, "subject": "Example subject",
                  "body": "Hi Test,\n\nThis is a sample body."}]
    out = Path(__file__).resolve().parent.parent / "drafts_sample.csv"
    if out.exists():
        out.unlink()
    print("Wrote", write_drafts(build_rows(sample_ai, sample_contacts, sample_news), out))
