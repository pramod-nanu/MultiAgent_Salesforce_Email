"""Steps 5.3 + 7.1: run the whole drafting chain in a fixed order.

  0. desk_clearer     - plain code: files away a finished drafts.csv
  1. news_collector   - plain code: downloads the articles
  2. news_summariser  - AI call 1: summaries + industry tags
  3. contacts_loader  - plain code: reads contacts from Salesforce (read-only)
  4. email_writer     - AI call 2: one email per contact, then drafts.csv

How many contacts: session state "contact_limit" (default 5).
"""

import asyncio
from typing import AsyncGenerator

from google.adk.agents import BaseAgent, SequentialAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.genai import types

from crm.contacts import fetch_contacts
from email_agent.agent import email_writer
from email_agent.drafts import clear_desk
from news_agent.agent import news_collector, news_summariser


class DeskClearer(BaseAgent):
    """Step 7.1, runs first (before any AI call): files away a finished
    drafts.csv, or stops the whole chain if approvals still need tasks."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        # If approvals still need tasks, clear_desk raises an error, which
        # stops the whole chain here, before any AI call.
        message = clear_desk()
        yield Event(
            author=self.name,
            invocation_id=ctx.invocation_id,
            content=types.Content(role="model", parts=[types.Part(text=message)]),
        )


class ContactsLoader(BaseAgent):
    """Reads contacts with plain code and puts them on the shared notepad."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        limit = int(ctx.session.state.get("contact_limit", 5))
        contacts = await asyncio.to_thread(fetch_contacts, limit)
        yield Event(
            author=self.name,
            invocation_id=ctx.invocation_id,    
            content=types.Content(
                role="model",
                parts=[types.Part(text=f"Loaded {len(contacts)} contacts.")],
            ),
            actions=EventActions(state_delta={"contacts": contacts}),
        )


root_agent = SequentialAgent(
    name="drafts_pipeline",
    description="News -> summaries -> contacts -> draft emails in drafts.csv.",
    sub_agents=[
        DeskClearer(name="desk_clearer",
                    description="Archives a finished drafts.csv (no AI)."),
        # clone(): each agent can belong to only one chain, and the originals
        # already belong to news_agent / email_agent.
        news_collector.clone(),
        news_summariser.clone(),
        ContactsLoader(name="contacts_loader",
                       description="Reads contacts from Salesforce (no AI)."),
        email_writer.clone(),
    ],
)
