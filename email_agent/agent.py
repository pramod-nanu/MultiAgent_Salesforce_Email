"""Step 5: email agent. ONE Gemini call writes an email for every contact.

Reads from session state (the shared notepad):
  - "news_summaries": written by news_agent (Step 4)
  - "contacts": list of {first_name, last_name, title, email, company,
                industry}; filled by the Salesforce step when joined in Step 7

The AI returns only contact_email, article_number, industry_match, subject
and body. Code then adds the exact link + sign-off and writes drafts.csv.
"""

import json

from google.adk.agents import LlmAgent
from google.genai import types
from pydantic import BaseModel, Field

from ai_config import MODEL, RETRY_CONFIG

from .drafts import build_rows, write_drafts


class EmailDraft(BaseModel):
    contact_email: str
    article_number: int = Field(description="Position of the chosen item in NEWS, starting at 1.")
    industry_match: bool
    subject: str = Field(description="At most 8 words.")
    body: str = Field(description="At most 135 words, no link, no sign-off.")


class EmailDrafts(BaseModel):
    emails: list[EmailDraft]


def save_drafts(callback_context) -> types.Content:
    """Runs after the AI replies (no AI call): builds and writes drafts.csv."""
    state = callback_context.state
    raw = state.get("email_ai_raw") or {}
    if isinstance(raw, str):
        raw = json.loads(raw)
    rows = build_rows(raw.get("emails", []),
                      state.get("contacts") or [],
                      state.get("news_summaries") or [])
    path = write_drafts(rows)
    return types.Content(
        role="model",
        parts=[types.Part(text=f"Wrote {len(rows)} drafts to {path.name}.")],
    )


email_writer = LlmAgent(
    name="email_writer",
    model=MODEL,
    generate_content_config=RETRY_CONFIG,  # auto-retry when Google is busy
    description="Writes one short personal email per contact in one call.",
    include_contents="none",
    instruction=(
        "You write short, personal sales emails for a health-industry sales team.\n\n"
        "For EACH contact in CONTACTS, write one email:\n\n"
        "1. Choose the news item:\n"
        "   - Pick ONE item from NEWS whose \"industry\" equals the contact's "
        "company industry.\n"
        "   - If several match, prefer the one most relevant to the contact's "
        "job title, and prefer health-specific news over general news.\n"
        "   - If none match, pick the most relevant health-specific item and "
        "set \"industry_match\" to false.\n"
        "   - article_number is the item's position in NEWS, starting at 1.\n\n"
        "2. Write the email:\n"
        "   - Subject: at most 8 words, mention the news topic, no clickbait, "
        "no ALL CAPS.\n"
        "   - Body: at most 135 words, plain text, in this order:\n"
        "       a) \"Hi <FirstName>,\" on its own line\n"
        "       b) 1 short sentence on the news, in your own words (do not copy "
        "the summary), using ONLY facts from its summary\n"
        "       c) 1-2 sentences on why it matters to someone in their role "
        "at <Company>\n"
        "       d) one soft question inviting a short call\n"
        "   - Do NOT add a link, a sign-off, or a name at the end; that is "
        "added automatically.\n"
        "   - Do not invent numbers, names, quotes, or claims about the "
        "contact's company.\n"
        "   - Do not promise prices, discounts, or results.\n\n"
        "Return for every contact: contact_email, article_number, "
        "industry_match, subject, body. Write exactly one email per contact.\n\n"
        "CONTACTS:\n{contacts}\n\n"
        "NEWS:\n{news_summaries}"
    ),
    output_schema=EmailDrafts,
    output_key="email_ai_raw",  # AI's part only; finished in save_drafts
    after_agent_callback=save_drafts,
)

root_agent = email_writer
