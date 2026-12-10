"""Steps 6.2 + 6.3: create Salesforce Tasks for every "yes" row in drafts.csv.

No AI calls. Safe to run again: rows that already have a task_id are skipped.

Run from the project root:
    python scripts/run_tasks.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tasks_agent.agent import create_tasks_for_approved  # noqa: E402

for line in create_tasks_for_approved():
    print(line)
