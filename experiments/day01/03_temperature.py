"""Experiment 3: temperature (randomness).

Run:  uv run python experiments/day01/03_temperature.py

The model picks each next token from a list of likely options. Temperature controls how
adventurous that pick is:
- temperature 0   -> nearly always the most likely token -> nearly the same answer each run
- temperature 1.5 -> less likely tokens get picked too    -> different wording each run

What to notice: the three low-temperature answers are (almost) the same; the
high-temperature ones differ. For ClaimCheck we will use LOW temperature, because a claim
decision must not change if you ask twice.
"""

from claimcheck.llm import ask

prompt = "Give a one-line, catchy slogan for a health insurance claim-checking app."

for temperature in (0.0, 1.5):
    print(f"\n--- temperature = {temperature} ---")
    for run in range(1, 4):
        print(f"run {run}: {ask(prompt, temperature=temperature).strip()}")
