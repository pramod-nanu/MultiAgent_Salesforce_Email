# Multi-Agent Salesforce Email Assistant

AI agents read today's healthcare news, pull contacts from Salesforce, and draft one personalised sales email per contact. A person approves or rejects each draft, and only approved emails become follow-up tasks in Salesforce.

Built with **Google ADK** and **Gemini**, and it runs entirely on free tiers.

```text
python run.py drafts    →   you mark yes / no in drafts.csv   →   python run.py tasks
```

## How it works

```mermaid
flowchart LR
    subgraph D["python run.py drafts"]
        direction TB
        A0["desk_clearer<br/>archive finished drafts"] --> A1["news_collector<br/>download articles"]
        A1 --> A2["news_summariser 🤖<br/>summary + industry tag"]
        A2 --> A3["contacts_loader<br/>read Salesforce contacts"]
        A3 --> A4["email_writer 🤖<br/>one email per contact"]
    end

    NEWS[("Healthcare Dive<br/>BioPharma Dive<br/>Fierce Healthcare")] --> A1
    SF1[("Salesforce<br/>read-only")] --> A3
    A4 --> CSV["drafts.csv"]
    CSV --> H{{"👤 Human review<br/>approved = yes / no"}}
    H --> T["task_creator<br/>python run.py tasks"]
    T --> SF2[("Salesforce<br/>one Task per 'yes'")]
    T -. "writes task_id back" .-> CSV
```

🤖 = uses Gemini. The other agents are plain Python.

1. **Collect.** The program reads the RSS feeds of three free healthcare news sites and keeps only the article text.
2. **Summarise.** One Gemini call summarises every article in 2 sentences and tags it with an industry (Healthcare, Biotechnology, Insurance or Technology).
3. **Load contacts.** A read-only Salesforce query fetches each contact's name, title, email, company and the company's industry.
4. **Write.** One Gemini call writes a short email for each contact, based on a news item from that contact's industry.
5. **Review.** The drafts go to `drafts.csv`. A person types `yes` or `no` in the `approved` column.
6. **Create tasks.** Each `yes` row becomes a Salesforce Task on that contact, with the email in its description. The new Task ID is written back to the row.

The program never sends email. The Task is a reminder for a salesperson to send the approved email.

### Example draft

> **Subject:** Voyager shelves tau-targeting Alzheimer's drug
>
> Hi Sara,
>
> Voyager Therapeutics recently discontinued its tau-directed antibody VY7523 after trial data showed it failed to slow brain lesion growth in Alzheimer's patients. For a director of research, navigating pipeline pivots like shifting focus to early-stage gene silencing platforms is a constant balancing act. Would you be open to a brief call to discuss your current research strategies?
>
> Read more: https://www.biopharmadive.com/news/voyager-discontinue-alzheimers-tau-antibody-gene-therapy/876965/
>
> Best regards,
> Alexander the Great

*(All contacts are made-up demo data.)*

## Design decisions

| Decision | Why |
|---|---|
| **A human approves every email** | The AI can pick the wrong story or phrase something badly. Nothing reaches Salesforce without a person saying yes. |
| **Salesforce writes are create-only** | `crm/tasks.py` has no update or delete code, so the program cannot damage existing records. |
| **Only 2 of 6 pipeline agents use AI** | Downloading, Salesforce access, CSV handling and task creation are plain code. That makes them cheaper, faster and predictable. |
| **One AI call per stage** | All articles are summarised in one call and all emails are written in one call. A full run costs 2 requests, well inside the free daily limit. |
| **The AI never writes links** | The AI returns an article *number*, and code fills in the exact title and URL. A mistyped or invented link is impossible. |
| **Structured output** | Both AI agents must fill a Pydantic schema, so code can check and use their answers. |
| **Re-runs don't duplicate** | Each created Task ID is saved in its CSV row right away, and rows that already have one are skipped. |
| **Approvals are never lost** | A new run archives a finished `drafts.csv` to `archive/`. It refuses to start, before any AI call, if an approved row still has no task. |
| **Auto-retry** | If Gemini answers "busy" (503) or 500, the request is retried up to 4 times with increasing waits. |
| **Secrets stay in `.env`** | Keys are never written in code, and `.env`, drafts and archives are git-ignored. |

## Tech stack

- **Google Agent Development Kit (ADK) 2.15:** `SequentialAgent`, `LlmAgent`, custom `BaseAgent`s and session state.
- **Gemini** `gemini-3.5-flash-lite` through the free Google AI Studio API.
- **Salesforce REST API** with OAuth 2.0 Client Credentials (Connected App).
- **Model Context Protocol (MCP):** `salesforce_agent/` is a separate demo agent that queries Salesforce through a read-only MCP server.
- **Python 3.12**, `requests` and `pydantic`.

## Project structure

```text
run.py               the two commands: drafts / tasks
ai_config.py         shared model name + retry settings
news/                download articles and keep only the text (no AI)
news_agent/          news_collector + news_summariser 🤖
email_agent/         email_writer 🤖 + drafts.csv writer and archiver
drafts_pipeline/     boss agent: archive → news → contacts → emails
tasks_agent/         task_creator: approved rows → Salesforce Tasks
crm/                 Salesforce: read contacts, create tasks (create-only)
salesforce_agent/    demo: chat with Salesforce through MCP (read-only)
hello_agent/         first "hello" agent
scripts/             small runners and the Salesforce login test
```

## Setup

**You need:**
- Python 3.12 and [uv](https://docs.astral.sh/uv/).
- A free Gemini API key from [Google AI Studio](https://aistudio.google.com/). No billing is needed.
- A free [Salesforce Developer Edition](https://developer.salesforce.com/signup) org. It needs:
  - a few Contacts with emails ending in `@example.com`, each linked to an Account whose Industry is one of the four tags;
  - a Connected App with the **Client Credentials** flow enabled.
- Node.js 22.15 or newer, but only for the optional `salesforce_agent` MCP demo.

**Install:**

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env        # then fill in your keys
python scripts/test_sf_login.py   # should list your contacts
```

## Usage

```bash
python run.py drafts            # writes drafts.csv (2 Gemini calls)
python run.py drafts --limit 1  # test with a single contact
# open drafts.csv, type yes or no in the "approved" column, save
python run.py tasks             # creates one Salesforce Task per "yes"
```

To watch the agents step by step, run `adk web` and open http://127.0.0.1:8000. There, choose `drafts_pipeline`, `tasks_agent`, `news_agent`, `email_agent` or `salesforce_agent`. The **State** tab shows the shared session state that each agent reads and writes.

## Possible next steps

- A daily scheduled run with a log file.
- Deploying to Google Cloud: Cloud Run or Vertex AI Agent Engine, with Cloud Scheduler for the daily trigger and a Google Sheet in place of `drafts.csv` for approvals.
- Sending approved emails directly from Salesforce, still only after human approval.
