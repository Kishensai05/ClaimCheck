"""Day 0 experiment: call Gemini WITHOUT the SDK, using plain HTTP.

Run:  uv run python experiments/day00/raw_api_call.py

The google-genai SDK (used in claimcheck/llm.py) is just a convenient wrapper. Underneath,
every LLM call is an ordinary HTTP request, the same kind your React app sends to your
Express backend. This script sends that request by hand so you can see:
  1. the URL, method and headers (the API key travels in a header)
  2. the JSON body you send
  3. the status code and JSON body you get back
"""

import json
import os

import requests  # a popular HTTP library (already installed, the SDK depends on it)
from dotenv import load_dotenv

load_dotenv()  # puts GEMINI_API_KEY and GEMINI_MODEL from .env into os.environ

model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

headers = {
    "Content-Type": "application/json",          # "the body is JSON"
    "x-goog-api-key": os.getenv("GEMINI_API_KEY", ""),  # who we are (never print this!)
}

body = {
    "systemInstruction": {"parts": [{"text": "Answer in one short sentence."}]},
    "contents": [{"role": "user", "parts": [{"text": "What does a health insurer do?"}]}],
    "generationConfig": {"temperature": 0.2},
}

print(f"POST {url}")
print("Request body:")
print(json.dumps(body, indent=2))

response = requests.post(url, headers=headers, json=body, timeout=60)

print(f"\nStatus code: {response.status_code}")  # 200 = OK, 4xx = our mistake, 5xx = theirs
data = response.json()

if response.ok:
    print("Answer text:", data["candidates"][0]["content"]["parts"][0]["text"])
    print("Token usage:", data.get("usageMetadata"))
    print("\nFull response JSON (this is what the SDK turns into a Python object):")
    print(json.dumps(data, indent=2)[:2000])
else:
    print("Error JSON:")
    print(json.dumps(data, indent=2))
