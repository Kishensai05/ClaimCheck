"""Experiment 4: the model has no memory between calls.

Run:  uv run python experiments/day01/04_stateless.py

Each API call starts from zero. Chat apps only *seem* to remember because they resend the
whole conversation every time. That conversation lives in the 'context window', and it
is the only thing the model can see.

This is the most important idea of Day 1: if information is not in the context window,
the model does not know it. RAG (Days 4-10) is the art of putting the RIGHT information
into the context window.
"""

from claimcheck.llm import ask

print("Call 1:", ask("My name is Kishen and my policy number is HX-2041. Just say OK."))
print("Call 2:", ask("What is my name and policy number?"))

print("\nNow we resend the earlier conversation ourselves, like a chat app does:")
history = (
    "User: My name is Kishen and my policy number is HX-2041. Just say OK.\n"
    "Assistant: OK.\n"
    "User: What is my name and policy number?"
)
print("Call 3:", ask(history))
