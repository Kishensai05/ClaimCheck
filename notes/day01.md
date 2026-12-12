# Day 1: What is an LLM? (and why ClaimCheck can't just "ask ChatGPT")

**Goal for today:** understand what actually happens when you call an LLM, and see with
your own eyes the problem that RAG solves.

**Time:** ~3 hours. Setup 30 min · reading 45 min · experiments 1 hr · your-turn tasks 45 min.

---

## 1. What an LLM is

An **LLM (Large Language Model)** is a program that does one thing: **given some text,
predict the next small piece of text.** Then it adds that piece and predicts the next
one, over and over, until the answer is complete.

Think of your phone keyboard's autocomplete, trained on a huge part of the internet,
books and code. To predict text that well, it had to absorb grammar, facts, reasoning
patterns and coding styles. That's why it *seems* to understand.

Three consequences that matter for everything we build:

1. **It predicts likely text, not true text.** Usually the likely answer is the true one.
   When it isn't, the model still produces a fluent, confident answer. That's a
   **hallucination**.
2. **It only knows what was in its training data**, up to a cutoff date. It has never
   seen *your* policy document.
3. **It has no memory.** Each call starts from zero (more in section 4).

You don't run the model yourself. It runs on Google's servers, and you talk to it over
an **API**, the same way your React apps talk to your Express backend: you send a request
(the prompt) and get a response (the text). The **API key** proves who you are.

## 2. Tokens: the unit of everything

The model doesn't see letters or words. Text is cut into **tokens**: common words are one
token, rarer words are split into pieces (`hospitalisation` → `hospital` + `isation`).

- English averages **about 4 characters per token** (about ¾ of a word).
- Malayalam and Hindi use **several times more tokens** for the same sentence.
- **Limits and prices are counted in tokens**, for both input (your prompt) and output
  (the answer).

**Experiment:** `02_tokens.py`

## 3. The context window: the model's working memory

The **context window** is the maximum number of tokens a model can look at in one
request: your instructions, the conversation, any documents you paste, and the answer.
Modern models have big windows (hundreds of thousands of tokens), but:

- more tokens = slower and more expensive (or hits free-tier limits faster);
- models pay less attention to details buried in the middle of a huge context
  (the "lost in the middle" problem);
- some documents (or many documents) still don't fit.

**Key idea of the whole project:** the model knows only (a) what it learned in training
and (b) what is in the context window right now. Your policy is not in (a). So it must go
into (b), and since we can't always fit all of it, we pick **the relevant parts**. That
picking is **RAG**.

## 4. LLMs are stateless

Each API call is independent. Chat apps resend the **whole conversation** on every
message, which is why long chats get slower. When we build the agent (Day 12), *we* will
manage this history.

**Experiment:** `04_stateless.py`

## 5. Temperature

At every step the model has a list of possible next tokens with probabilities.
**Temperature** controls how it picks:

| Temperature | Behaviour | Use for |
|---|---|---|
| 0 – 0.3 | Almost always the most likely token → consistent | Facts, extraction, claim decisions ✅ |
| 0.7 – 1.0 | Balanced | General chat |
| 1.2+ | Surprising choices → creative, less reliable | Brainstorming, slogans |

ClaimCheck uses low temperature: a claim decision must not change if you ask twice.

**Experiment:** `03_temperature.py`

## 6. System prompt vs user prompt

- **System prompt (system instruction):** standing rules for the model's behaviour.
  "You are an insurance claims assistant. Answer only from the policy text. If unsure,
  say so."
- **User prompt:** the actual question.

`ask()` in `claimcheck/llm.py` takes both. We'll use system prompts heavily from Day 2.

## 7. Hallucination, and the fix: RAG

**Experiment:** `05_hallucination.py`

In Part A the model has never seen "Suraksha Gold", so it answers from general knowledge
(Indian policies *often* have 24-month cataract waiting periods), possibly with confident
wrong details. In Part B we paste the clause into the prompt, and the answer follows
*that* policy, with citations.

That is **RAG: Retrieval-Augmented Generation**:
- **Retrieval:** find the relevant clauses in the policy (Days 4–9 teach how to find
  them in a 60-page PDF automatically);
- **Augmented:** put them into the prompt;
- **Generation:** the LLM writes the answer from them.

---

## Do the experiments

From the ClaimCheck folder, run each one and **read its comments first**:

```powershell
uv run python experiments/day01/01_hello_llm.py
uv run python experiments/day01/02_tokens.py
uv run python experiments/day01/03_temperature.py
uv run python experiments/day01/04_stateless.py
uv run python experiments/day01/05_hallucination.py
```

Then open `claimcheck/llm.py` and read it top to bottom. It's about 40 lines, and every
later day uses it.

## Your turn (do these yourself)

1. **Tokens:** add your own lines to `samples` in `02_tokens.py`, for example a Hindi
   sentence and a line of Python code. Which costs the most tokens per character?
2. **Temperature:** in `03_temperature.py`, try temperature `0.7`. Where does it sit
   between the two?
3. **System prompt:** in `01_hello_llm.py`, add `system="Explain like I'm 10 years old."`
   to the `ask(...)` call. Then try `system="Reply only in Malayalam."`
4. **Break the RAG preview:** in `05_hallucination.py` Part B, ask about something the
   clause does *not* cover ("Is dental treatment covered?"). Does the model admit it
   doesn't know, or does it make something up? Then add "If the policy text does not
   answer the question, say 'Not in the provided policy text'" to the prompt and compare.
   *You just did your first prompt engineering for groundedness.*

Write down what you observe for each. You'll use these observations in interviews.

## Interview questions (practise saying these out loud)

**Q1. What is an LLM, in one minute?**
> A model trained to predict the next token of text, on a huge corpus. Generating one
> token at a time, it can answer questions, summarise or write code. It produces
> *likely* text, not *verified* text, so it can hallucinate, and it only knows its
> training data plus whatever is in the prompt.

**Q2. What is a context window, and why does it matter for your project?**
> It's the maximum number of tokens the model can see in one request, including the
> answer. A policy wording can be tens of thousands of tokens, and putting everything in
> is slow, costly and less accurate. So ClaimCheck retrieves only the relevant clauses
> and puts those into the context. That's RAG.

**Q3. Why does ClaimCheck use a low temperature?**
> Temperature controls randomness when choosing the next token. A claim decision should
> be consistent and repeatable, so I use a temperature near 0. High temperature is for
> creative tasks.

**Q4. Why not just ask ChatGPT about my policy?**
> It has never seen my specific policy, so it answers from general patterns, which may
> be wrong for my plan. I showed this in an experiment: without the clause it gave a
> generic answer; with the clause in the prompt it gave the policy's actual figures and
> cited the clause.

## Words learned today
LLM · token · context window · API key · prompt · system prompt · temperature ·
stateless · hallucination · RAG
