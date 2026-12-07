from google.adk.agents import Agent

root_agent = Agent(
    name="hello_agent",
    model="gemini-3.5-flash-lite",
    description="A friendly test assistant.",
    instruction="You are a friendly assistant. Answer briefly, in 1-3 sentences.",
)
