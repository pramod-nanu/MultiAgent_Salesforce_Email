"""Step 7.2: the whole project in two commands.

    python run.py drafts         # news + contacts -> drafts.csv (2 AI calls)
    python run.py drafts --limit 1   # same, 1 contact only (for testing)
    (open drafts.csv, type yes / no in the "approved" column, save)
    python run.py tasks          # every "yes" -> one Salesforce Task (no AI)
"""

import argparse
import asyncio
import sys

from scripts.run_drafts import main as run_drafts
from tasks_agent.agent import create_tasks_for_approved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["drafts", "tasks"])
    parser.add_argument("--limit", type=int, default=5,
                        help="how many contacts (drafts only, default 5)")
    args = parser.parse_args()

    try:
        if args.command == "drafts":
            asyncio.run(run_drafts(args.limit))
            print("\nNext: open drafts.csv, type yes or no in the 'approved' "
                  "column, save, then run:  python run.py tasks")
        else:
            for line in create_tasks_for_approved():
                print(line)
    except RuntimeError as err:  # our own safety stops, e.g. approvals waiting
        print(f"STOPPED: {err}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
