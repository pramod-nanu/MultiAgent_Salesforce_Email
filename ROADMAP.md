# Project Roadmap: Multi-Agent Salesforce Email System

## What we are building

You run one command. Agents read news, fetch 5 contacts from Salesforce, and write one draft email per contact into a file. You mark yes or no on each draft. You run a second command, and every "yes" becomes a task in Salesforce.

**Rule: ₹0 cost.** Never add a card or payment method anywhere. If anything asks for one, stop.

## How we work

Before every sub-step: what we do, what changes, why, how we check, and who does it. Wait for a "yes" before starting. After each sub-step, check it together before moving on.

---

## Step 1: Prepare your Mac
**Goal:** your Mac is ready to run the project.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 1.1 | Python 3.12 available (via uv) | ADK needs Python 3.10 or newer | `uv run --python 3.12 python --version` | ✅ Done (already installed) |
| 1.2 | Create the virtual environment `.venv` from Python 3.12 | Keeps this project's packages separate | `.venv/bin/python --version` shows 3.12 | ✅ Done |
| 1.3 | Start git and create `.gitignore` | Protects secret keys from day 1 | `git status` does not show `.venv` or `.env` | ✅ Done |
| 1.4 | Install ADK | Agent building blocks and the browser test page | `adk --version` prints a version | ✅ Done (ADK 2.15.1) |

## Step 2: First agent
**Goal:** one simple agent talks to you in the browser, using the free Gemini key.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 2.1 | Create a free Gemini key in Google AI Studio, with **no card** | The program needs a key to use the AI; no card means no bill | AI Studio shows "Free tier", no billing | ✅ Done (key accepted by Google) |
| 2.2 | Look at the free daily limits and choose a model | Pick the model with the most free calls per day | Numbers written down | ✅ Done — `gemini-3.5-flash-lite` (15 RPM, 250K TPM, 500 RPD) |
| 2.3 | Put the key in a hidden `.env` file | Keeps the key out of the code and off GitHub | `git status` does not list `.env` | ✅ Done |
| 2.4 | Build a "hello" agent and chat with it | Proves Python, ADK and the key work together | It replies in the browser | ✅ Done |

## Step 3: Salesforce agent
**Goal:** an agent reads your contacts from Salesforce.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 3.1 | Free Salesforce Developer account with 5 made-up contacts, each with an industry | Emails are personalised from name, title, company, industry | 5 contacts visible in Salesforce | ✅ Done (5 health-sector contacts) |
| 3.2 | Create a login "key card" (Connected App, Client Credentials) | The program logs in by itself; the old password method is blocked on new accounts | A small test login succeeds | ✅ Done (`scripts/test_sf_login.py` shows 5 contacts) |
| 3.3 | Connect the ready-made Salesforce connector (MCP) for **reading** only | No Salesforce code to write; reading can't damage anything | The agent starts without errors | ✅ Done (needed Node ≥22.15; upgraded to v26.14.0) |
| 3.4 | Ask the agent "show my contacts" | Proves the answer came from Salesforce, not made up by the AI | Tool call visible; names match Salesforce | ✅ Done |

## Step 4: News agents
**Goal:** short summaries of fresh news articles.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 4.1 | Pick 2–3 news sites that open without a login | Paywalls block us; fewer sites use fewer free calls | Open in a private browser window | ✅ Done — Healthcare Dive, BioPharma Dive, Fierce Healthcare (all have free RSS) |
| 4.2 | Python code that downloads a page and keeps only the article text | The AI can't open websites; plain code uses no free calls | Running it alone prints article text | ✅ Done (`news/fetch_news.py`: 9 articles, 3 per site) |
| 4.3 | Agent 1 collects articles; Agent 2 summarises all of them in **one** AI call | One job per agent, while saving free calls | Summaries are short and match the articles | ✅ Done (AI returns only number/tag/summary; code fills exact links) |
| 4.4 | Save summaries in the shared notepad ("session state") | The email agent reuses them without revisiting sites | The State tab in the test page shows them | ✅ Done (`news_summaries`: 9 items, exact links merged by code) |

## Step 5: Email agent
**Goal:** a file of draft emails, one per contact.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 5.1 | Email instructions: pick news matching the contact's industry; subject plus body of at most 150 words | The original specification; makes emails personal | Read the emails ourselves | ✅ Done (in `email_agent/agent.py`; sender "Alexander the Great"; code adds link + sign-off) |
| 5.2 | Save drafts in `drafts.csv` with an empty "approved" column | Free stand-in for the original Google Sheet | One row per contact | ✅ Done (`email_agent/drafts.py`; won't overwrite approvals) |
| 5.3 | Test with 1 contact, then all 5 (in one AI call) | Mistakes cost fewer free calls | 5 rows, each body ≤150 words | ✅ Done (`scripts/run_drafts.py`: 5 rows, 53–71 words) |

## Step 6: Approval and tasks
**Goal:** only the emails you approve become Salesforce tasks.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 6.1 | You type yes or no in the "approved" column | A person checks every email first ("human-in-the-loop") | The file saves correctly in VS Code | ✅ Done (4 yes, 1 no) |
| 6.2 | Python function that can **only create** a task, used by a task agent | It can't delete anything, because it has no delete code | The task appears on the right contact | ✅ Done (`crm/tasks.py`, `tasks_agent/`; 4 tasks, "no" row skipped) |
| 6.3 | Write the new task's ID back into the CSV row | Running again must not create duplicates | Run twice, still one task per contact | ✅ Done (`scripts/run_tasks.py` run twice: no duplicates) |

## Step 7: Join everything
**Goal:** one command runs the whole chain.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 7.1 | Fixed-order "boss" agent (SequentialAgent) for news → contacts → emails, and a second one for tasks | Makes it multi-agent; the fixed order uses no extra free calls | Agents run in order in the test page | ✅ Done (`drafts_pipeline` + `tasks_agent` in the browser; finished drafts filed to `archive/`; auto-retry on Google 503) |
| 7.2 | Run the full chain and fix what breaks | Pieces that work alone often fail when joined | A full run finishes and the drafts file is correct | ✅ Done (`python run.py drafts` / `python run.py tasks`; re-run made no duplicates) |
| 7.3 | (Optional) A daily timer on the Mac, plus a run log | Free replacement for the cloud scheduler | The log gets a new line after each run | |

## Step 8: Make it resume-ready
**Goal:** a project you can show and explain.

| # | What | Why | How we check | Status |
|---|---|---|---|---|
| 8.1 | README with a diagram and run instructions | Reviewers read this before any code | It reads well on GitHub | ✅ Done (README with Mermaid diagram, requirements.txt, .env.example) |
| 8.2 | Upload to GitHub with no keys and no client name | Keys must never be public; the idea came from a real client | Search the repo: no key, no client name | ✅ Done (public repo; full-history scan clean; noreply commit email) |
| 8.3 | Prepare interview answers | Explain why several agents, what MCP is, how approval works, how to deploy on Google Cloud | Explain each one out loud | |

---

**Each new Terminal session for this project:**
```
cd /Users/pramod/Work/MultiAgent_Salesforce_Email
source .venv/bin/activate
```
