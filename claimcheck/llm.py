"""Day 1: the smallest possible wrapper around the Gemini API.

Every later day builds on these two functions, so it is worth understanding them fully.
"""

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Read the .env file in the project folder and put GEMINI_API_KEY / GEMINI_MODEL into
# os.environ. The key stays out of the code, so the code can be public on GitHub.
load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def get_client() -> genai.Client:
    """Create a Gemini client. It reads GEMINI_API_KEY from the environment."""
    if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") == "paste-your-key-here":
        raise SystemExit(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and paste your key "
            "from https://aistudio.google.com/apikey (see SETUP_WINDOWS.md, step 5)."
        )
    return genai.Client()


def ask(
    prompt: str,
    system: str | None = None,
    temperature: float = 0.2,
    show_usage: bool = False,
) -> str:
    """Send one prompt to the model and return its text answer.

    prompt:       what the user asks
    system:       standing instructions for the model ("You are an insurance expert...")
    temperature:  0 = most predictable, higher = more varied / creative
    show_usage:   print how many tokens the call used (tokens = what you pay / are limited by)
    """
    client = get_client()
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
        ),
    )
    if show_usage:
        u = response.usage_metadata
        print(
            f"[tokens] input={u.prompt_token_count}  output={u.candidates_token_count}  "
            f"thinking={getattr(u, 'thoughts_token_count', None) or 0}  "
            f"total={u.total_token_count}"
        )
    return response.text or ""
