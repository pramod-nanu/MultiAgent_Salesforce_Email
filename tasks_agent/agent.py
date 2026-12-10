"""Steps 6.2 + 6.3: turn every approved draft into one Salesforce Task.

Plain code, no AI calls. For each row in drafts.csv with approved = "yes"
and an empty task_id, it creates a Task on that contact and writes the new
Task Id back into the row right away. Rows with a task_id are skipped, so
running this again never creates duplicates. Rows marked "no" are skipped.
"""

import asyncio
import csv
import os
from pathlib import Path
from typing import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event
from google.genai import types

from crm.tasks import SalesforceSession
from email_agent.drafts import DRAFTS_PATH


def _save(path: Path, rows: list[dict], columns: list[str]) -> None:
    """Write to a temp file, then swap it in, so the CSV is never half-written."""
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, path)


def create_tasks_for_approved(path: Path = DRAFTS_PATH) -> list[str]:
    """Returns one line per row describing what happened."""
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = list(reader.fieldnames or [])
        rows = list(reader)
    if "task_id" not in columns:
        columns.append("task_id")

    sf = None
    report = []
    for row in rows:
        name = row["contact_name"]
        approved = (row.get("approved") or "").strip().lower()
        if (row.get("task_id") or "").strip():
            report.append(f"{name}: skipped, task already exists ({row['task_id']})")
            continue
        if approved != "yes":
            report.append(f"{name}: skipped, approved = {approved or 'empty'}")
            continue
        sf = sf or SalesforceSession()
        contact_id = sf.find_contact_id(row["contact_email"])
        if not contact_id:
            report.append(f"{name}: skipped, contact not found in Salesforce")
            continue
        row["task_id"] = sf.create_task(
            contact_id, f"Email: {row['subject']}", row["body"])
        _save(path, rows, columns)  # save right away: no duplicates on a crash
        report.append(f"{name}: created task {row['task_id']}")

    _save(path, rows, columns)
    return report


class TaskCreator(BaseAgent):
    """Agent wrapper so the task step can join the boss agent in Step 7."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        report = await asyncio.to_thread(create_tasks_for_approved)
        yield Event(
            author=self.name,
            invocation_id=ctx.invocation_id,
            content=types.Content(role="model",
                                  parts=[types.Part(text="\n".join(report))]),
        )


root_agent = TaskCreator(
    name="task_creator",
    description="Creates one Salesforce Task per approved draft (no AI).",
)
