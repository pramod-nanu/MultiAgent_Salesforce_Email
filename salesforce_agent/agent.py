"""Salesforce agent (Step 3.3): reads contacts through the Salesforce MCP server.

READ-ONLY: the tool filter below exposes only 3 read tools. The server's
write/delete/code tools exist but are never shown to the agent.
Keys come from .env (SF_DOMAIN, SF_CLIENT_ID, SF_CLIENT_SECRET), never from code.
"""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StdioServerParameters,
)

load_dotenv()

READ_ONLY_TOOLS = [
    "salesforce_query_records",
    "salesforce_describe_object",
    "salesforce_search_objects",
]

domain = os.getenv("SF_DOMAIN", "").strip().removeprefix("https://").rstrip("/")

salesforce_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            # Pinned version so an unexpected update can't change behaviour.
            args=["-y", "@tsmztech/mcp-server-salesforce@0.0.8"],
            env={
                "PATH": os.environ.get("PATH", ""),
                "HOME": os.environ.get("HOME", ""),
                "SALESFORCE_CONNECTION_TYPE": "OAuth_2.0_Client_Credentials",
                "SALESFORCE_CLIENT_ID": os.getenv("SF_CLIENT_ID", ""),
                "SALESFORCE_CLIENT_SECRET": os.getenv("SF_CLIENT_SECRET", ""),
                "SALESFORCE_INSTANCE_URL": f"https://{domain}",
                "SALESFORCE_API_VERSION": "62.0",
            },
        ),
        # First run downloads the server via npx, which can take a while.
        timeout=60,
    ),
    tool_filter=READ_ONLY_TOOLS,
)

root_agent = Agent(
    name="salesforce_agent",
    model="gemini-3.5-flash-lite",
    description="Reads contacts from Salesforce (read-only).",
    instruction=(
        "You help the user look up Salesforce data. "
        "Always use the Salesforce tools to answer; never invent contacts or companies. "
        "For contacts, query Contact with FirstName, LastName, Title, Email, "
        "Account.Name and Account.Industry. "
        "If a tool returns an error, show the error briefly instead of guessing. "
        "Answer as a short list."
    ),
    tools=[salesforce_tools],
)
