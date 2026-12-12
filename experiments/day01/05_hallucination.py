"""Experiment 5: why ClaimCheck needs RAG.

Run:  uv run python experiments/day01/05_hallucination.py

Part A asks about a policy the model has never seen. It can only answer from general
knowledge picked up in training, and often answers confidently anyway. That is a
'hallucination' when it is wrong.

Part B puts the actual policy clause into the prompt. Now the answer comes from YOUR
policy. This is the whole idea of RAG in miniature: Retrieve the relevant text, Augment
the prompt with it, then Generate the answer.

(The insurer, plan and clause below are made up for this experiment.)
"""

from claimcheck.llm import ask

question = (
    "I have the 'Suraksha Gold' health plan from Demo Health Insurance, bought 8 months "
    "ago. I need cataract surgery that costs Rs 60,000. Is it covered and how much will "
    "the insurer pay?"
)

print("=== Part A: no policy text given ===")
print(ask(question))

clause = """
Demo Health Insurance - Suraksha Gold - Policy Wording
Clause 4.2 Specified Disease Waiting Period: Cataract is covered after a waiting period of
6 months from policy inception.
Clause 5.3 Sub-limits: Cataract surgery is payable up to Rs 40,000 per eye per policy year.
"""

print("\n=== Part B: the policy clause is in the prompt ===")
print(
    ask(
        f"Answer ONLY from the policy text below and cite the clause numbers.\n\n"
        f"POLICY TEXT:\n{clause}\n\nQUESTION: {question}",
        temperature=0.0,
    )
)
