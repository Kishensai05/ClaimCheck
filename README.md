# ClaimCheck

**Check an Indian health-insurance claim against the policy wording, with a citation
for every decision.**

Upload a policy PDF and a hospital bill. ClaimCheck finds the policy clauses that apply
to each bill item (room-rent limits, waiting periods, exclusions, co-payment), works out
what the insurer should pay, explains each deduction with the clause it comes from, and
can draft a grievance letter.

> This project is being built **day by day** while learning LLMs, RAG and AI agents from
> scratch. Each day adds one concept and one commit. Lesson notes and interview
> questions for each day are in [`notes/`](notes/).

## Progress

**Part 1: LLM basics**
- [x] Day 0: Setup ([SETUP_WINDOWS.md](SETUP_WINDOWS.md))
- [x] Day 1: What an LLM is: tokens, context window, temperature, hallucination ([notes](notes/day01.md))
- [ ] Day 2: Prompting and structured output: hospital bill → JSON
- [ ] Day 3: Reading a policy PDF, and why "paste the whole PDF" fails

**Part 2: RAG**
- [ ] Day 4: Chunking
- [ ] Day 5: Embeddings and semantic search
- [ ] Day 6: Vector database (Qdrant)
- [ ] Day 7: First full RAG pipeline with citations
- [ ] Day 8: Keyword search (BM25) and hybrid search
- [ ] Day 9: Reranking
- [ ] Day 10: Evaluating retrieval

**Part 3: Agents**
- [ ] Day 11: Tool calling
- [ ] Day 12: An agent loop from scratch
- [ ] Day 13: Deterministic claim calculator as a tool
- [ ] Day 14: LangGraph
- [ ] Day 15: Full bill audit workflow
- [ ] Day 16: Guardrails, human review, appeal letter
- [ ] Day 17: Evaluating answers with an LLM judge

**Part 4: Product**
- [ ] Day 18: FastAPI backend
- [ ] Day 19: React frontend
- [ ] Day 20: Docker and deployment
- [ ] Day 21: Demo, write-up, interview prep

## Run it

See [SETUP_WINDOWS.md](SETUP_WINDOWS.md). In short:

```bash
uv sync
cp .env.example .env        # then add your free Gemini API key
uv run python experiments/day01/01_hello_llm.py
```

## Repository layout

```
claimcheck/        the application code; grows every day
experiments/dayNN/ small scripts used to learn each day's concept
notes/dayNN.md     each day's lesson notes and interview questions
```
