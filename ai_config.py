"""Shared AI settings for every Gemini agent in this project."""

from google.genai import types

MODEL = "gemini-3.5-flash-lite"

# If Google answers "busy" (503) or has a server hiccup (500), wait and try
# again: about 5s, then 10s, then 20s, up to 4 attempts in total.
RETRY_CONFIG = types.GenerateContentConfig(
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            attempts=4,
            initial_delay=5,
            max_delay=60,
            http_status_codes=[500, 503],
        )
    )
)
