"""Step 5.3: run drafts_pipeline from the terminal and write drafts.csv.

Uses 2 free AI calls per run. Salesforce is only read.

Run from the project root:
    python scripts/run_drafts.py            # all 5 contacts
    python scripts/run_drafts.py --limit 1  # just 1 contact (test)
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402
from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

load_dotenv()

from drafts_pipeline.agent import root_agent  # noqa: E402


async def main(limit: int) -> None:
    runner = InMemoryRunner(agent=root_agent, app_name="drafts_pipeline")
    session = await runner.session_service.create_session(
        app_name="drafts_pipeline", user_id="me",
        state={"contact_limit": limit},
    )
    message = types.Content(role="user", parts=[types.Part(text="go")])
    async for event in runner.run_async(
        user_id="me", session_id=session.id, new_message=message
    ):
        if event.content and event.content.parts and event.author != "news_summariser":
            text = event.content.parts[0].text or ""
            if text.lstrip().startswith("{"):
                continue  # the AI's raw JSON answer; the next line sums it up
            print(f"[{event.author}] {text[:200]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=5)
    asyncio.run(main(parser.parse_args().limit))
