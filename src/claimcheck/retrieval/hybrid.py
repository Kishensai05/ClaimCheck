"""Hybrid retrieval: BM25 + dense, merged with Reciprocal Rank Fusion, then reranked.

RRF uses ranks rather than raw scores, so BM25 scores (unbounded) and cosine similarities
(-1..1) can be merged without any tuning: score = sum over retrievers of 1 / (k + rank)."""

from claimcheck.models import Chunk, RetrievedChunk


def reciprocal_rank_fusion(
    ranked_lists: dict[str, list[Chunk]], k: int = 60
) -> list[RetrievedChunk]:
    fused: dict[str, RetrievedChunk] = {}
    for source, chunks in ranked_lists.items():
        for rank, chunk in enumerate(chunks, start=1):
            hit = fused.setdefault(chunk.chunk_id, RetrievedChunk(chunk=chunk, score=0.0))
            hit.score += 1.0 / (k + rank)
            hit.sources[source] = rank
    return sorted(fused.values(), key=lambda h: h.score, reverse=True)
