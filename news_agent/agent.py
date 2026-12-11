"""Steps 4.3 + 4.4: news pipeline made of two agents run in a fixed order.

  1. news_collector  - plain code (no AI): runs news/fetch_news.py and puts the
                       articles into session state as "articles_text".
  2. news_summariser - Gemini, ONE call: summarises all articles and tags each
                       with an industry. Saved to session state as "news_summaries".

The SequentialAgent "news_agent" runs 1 then 2.
"""

import asyncio
import json
from typing import AsyncGenerator, Literal

from google.adk.agents import BaseAgent, LlmAgent, SequentialAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.genai import types
from pydantic import BaseModel, Field

from ai_config import MODEL, RETRY_CONFIG

from news.fetch_news import fetch_articles

# Must match the Industry values used on the Salesforce Accounts.
Industry = Literal["Healthcare", "Biotechnology", "Insurance", "Technology"]


class NewsCollector(BaseAgent):
    """Agent 1: fetches articles with plain Python. Uses no AI calls."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        # fetch_articles is slow (polite 1s delays), so run it off the main loop.
        articles = await asyncio.to_thread(fetch_articles)

        blocks = [
            f"### Article {i}\nSource: {a['source']}\nTitle: {a['title']}\n"
            f"URL: {a['url']}\nPublished: {a['published']}\n\n{a['text']}"
            for i, a in enumerate(articles, 1)
        ]
        yield Event(
            author=self.name,
            invocation_id=ctx.invocation_id,
            content=types.Content(
                role="model",
                parts=[types.Part(text=f"Collected {len(articles)} articles.")],
            ),
            actions=EventActions(
                state_delta={
                    "articles_text": "\n\n".join(blocks),
                    # Exact source/title/url, used later instead of AI copies.
                    "articles": [
                        {k: a[k] for k in ("source", "title", "url", "published")}
                        for a in articles
                    ],
                }
            ),
        )


class ArticleSummary(BaseModel):
    # The AI returns only the article NUMBER; code fills in the exact
    # source/title/url afterwards, so links can never be mistyped by the AI.
    article_number: int = Field(description="The N from '### Article N'.")
    industry: Industry = Field(
        description="Which contact industry this news is most useful for."
    )
    summary: str = Field(description="Exactly 2 plain sentences.")


class NewsSummaries(BaseModel):
    articles: list[ArticleSummary]


def merge_exact_details(callback_context) -> types.Content:
    """Runs after the AI replies (no AI call): joins each AI summary with the
    exact source/title/url from the collector, saves it as "news_summaries"."""
    state = callback_context.state
    raw = state.get("news_ai_raw") or {}
    if isinstance(raw, str):
        raw = json.loads(raw)
    articles = state.get("articles") or []

    merged = []
    for item in raw.get("articles", []):
        n = item.get("article_number")
        if not isinstance(n, int) or not 1 <= n <= len(articles):
            continue  # AI gave a number that doesn't exist: drop it.
        merged.append({**articles[n - 1],
                       "industry": item["industry"],
                       "summary": item["summary"]})

    state["news_summaries"] = merged  # Step 4.4: the shared notepad
    return types.Content(
        role="model",
        parts=[types.Part(text=json.dumps(merged, indent=2, ensure_ascii=False))],
    )


news_collector = NewsCollector(
    name="news_collector",
    description="Downloads the latest health news articles (no AI).",
)

news_summariser = LlmAgent(
    name="news_summariser",
    model=MODEL,
    generate_content_config=RETRY_CONFIG,  # auto-retry when Google is busy
    description="Summarises all collected articles in one call.",
    # Don't resend the chat history: the articles below are all it needs.
    include_contents="none",
    instruction=(
        "You summarise health-industry news for a sales team.\n"
        "For EVERY article below, return: its article_number (the N in "
        "'### Article N'), an industry tag, and a summary of exactly 2 plain "
        "sentences.\n"
        "Industry tag rules - pick the ONE best fit:\n"
        "- Healthcare: hospitals, clinics, diagnostics, providers, health policy\n"
        "- Biotechnology: drug development, trials, biotech companies\n"
        "- Insurance: payers, health plans, Medicare/Medicaid coverage, claims\n"
        "- Technology: health IT, AI, software, digital health products\n"
        "Use only facts stated in the article. Do not invent numbers or names.\n\n"
        "ARTICLES:\n{articles_text}"
    ),
    output_schema=NewsSummaries,
    output_key="news_ai_raw",  # AI's part only; merged below
    after_agent_callback=merge_exact_details,
)

root_agent = SequentialAgent(
    name="news_agent",
    description="Collects health news, then summarises it in one AI call.",
    sub_agents=[news_collector, news_summariser],
)
