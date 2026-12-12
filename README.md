# ClaimCheck

**An agentic RAG assistant that checks Indian health-insurance claims against the policy
wording and IRDAI regulations, and cites the exact clause behind every decision.**

Upload your policy PDF and your hospital bill. ClaimCheck goes through the bill line by
line, finds the policy clauses that apply (room-rent caps, waiting periods, exclusions,
co-payment, non-payable items), works out what the insurer should pay, and explains every
deduction with a clause citation. If a claim was rejected or partly paid, it drafts a
grievance letter that cites the clauses and the IRDAI rules.

> **Why:** policy wordings are long legal documents that most policyholders never read.
> Deductions such as *proportionate room-rent deduction* or *non-payable consumables* are
> rarely understood until the bill arrives, and many disputes end up with the Insurance
> Ombudsman. ClaimCheck makes the policy readable at the moment it matters.

## Architecture

```
                 ┌──────────────── Ingestion ────────────────┐
 policy.pdf ───▶ │ PyMuPDF layout parse → header/footer strip │
 IRDAI regs ───▶ │ → clause-aware chunking (4.1.2, Excl03…)   │──▶ Qdrant (dense) + BM25 (sparse)
                 └────────────────────────────────────────────┘
                                                                      │
 bill.pdf ──▶ structured extraction (LLM → Pydantic line items)       │
                    │                                                 ▼
                    ▼                                  Hybrid retrieval (RRF) → cross-encoder rerank
           ┌──────── LangGraph agent ────────┐                        ▲
           │ plan → for each line item:      │── retrieve_clauses ────┘
           │   retrieve → judge (LLM)        │
           │ → compute payable (pure Python, │── calculator: room-rent proportion,
           │   never the LLM)                │   co-pay, sub-limits, non-payables
           │ → verify citations → report     │
           │ → [human review] → appeal draft │
           └─────────────────────────────────┘
```

Design decisions worth knowing:

| Decision | Why |
|---|---|
| **Clause-aware chunking**, not fixed-size | A fixed window separates "Cataract" from "24 months waiting period". One chunk per clause also gives exact citations. |
| **Contextual chunk headers** | `Section C > 3.1 In-patient > 3.1.1 Room Rent` is prepended before indexing, so short clauses stay findable. |
| **Hybrid BM25 + dense, fused with RRF** | Insurance text is full of exact tokens (`Excl03`, `ICU`, `PED`, `24 months`) that embeddings blur. RRF merges by rank, with no score tuning. |
| **Cross-encoder reranking** | Tells "cataract is covered after 24 months" apart from "cataract is excluded". |
| **The LLM never does arithmetic** | Amounts come from a tested Python calculator. The LLM classifies line items and explains; Python computes. |
| **Citation verification** | Every clause the answer cites must exist in the retrieved set, otherwise the answer is regenerated. |
| **Free to run** | Local `bge-small` embeddings and `bge-reranker` on CPU, the Gemini free tier for the LLM, and embedded Qdrant. |

## Quick start

```bash
uv sync --extra local --extra gemini --group dev
cp .env.example .env                       # add GEMINI_API_KEY (free) for Phase 2+

uv run python -m claimcheck.ingest.sample_policy     # builds data/samples/sample_policy.pdf
uv run claimcheck ingest data/samples/sample_policy.pdf --title "Demo Health Policy" --doc-id demo
uv run claimcheck chunks demo              # see how the PDF was split into clauses
uv run claimcheck search "is cataract surgery covered in my first year?"
uv run pytest
```

The sample policy is **synthetic** (a made-up insurer), built to resemble real policy
layouts for tests. For real use, download any insurer's public *policy wording* PDF.

## Roadmap (4 weeks)

- [x] **Week 1: Retrieval foundation.** Layout-aware PDF parsing, clause chunking,
      hybrid search, reranking, CLI, tests.
- [ ] Week 1: Ingest 3 real policy wordings + the IRDAI Health Insurance Master Circular;
      handle tables (sub-limit schedules).
- [ ] **Week 2: Agent.** Bill → structured line items; LangGraph workflow (plan, retrieve,
      judge, calculate, verify, report); deterministic claim calculator; appeal-letter drafting.
- [ ] **Week 3: Evaluation.** 60+ question golden set; retrieval Recall@k / MRR, answer
      faithfulness and citation accuracy; ablations (BM25 vs dense vs hybrid vs +rerank);
      tracing with Langfuse.
- [ ] **Week 4: Product.** FastAPI backend, React UI (upload, report with clickable
      citations), Docker Compose, deploy, demo video.

## Results

_Filled in during Week 3 from the evaluation harness: retrieval and answer-quality numbers
for each configuration._
