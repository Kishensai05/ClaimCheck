"""Experiment 1: your first LLM call.

Run:  uv run python experiments/day01/01_hello_llm.py

What to notice:
- The answer comes back as plain text.
- The [tokens] line: input = your prompt, output = the answer. Every limit and every
  price in the LLM world is counted in tokens, not words or characters.
"""

from claimcheck.llm import MODEL, ask

print(f"Using model: {MODEL}\n")

answer = ask(
    "In 3 short bullet points, what is a health insurance 'waiting period' in India?",
    show_usage=True,
)
print(answer)
