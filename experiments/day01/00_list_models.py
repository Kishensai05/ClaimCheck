"""List the Gemini models your API key can use.

Run:  uv run python experiments/day01/00_list_models.py
Use this if you get a "model not found" error, then set GEMINI_MODEL in .env.
"""

from claimcheck.llm import get_client

client = get_client()
for model in client.models.list():
    # Only models that can generate text are useful to us today.
    if "generateContent" in (model.supported_actions or []):
        print(model.name)
