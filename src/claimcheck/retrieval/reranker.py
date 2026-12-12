"""Second-stage reranking. A cross-encoder reads (query, clause) together, so it can tell
'cataract IS covered after 24 months' apart from 'cataract is EXCLUDED' far better than
the first-stage retrievers, which score query and clause separately."""

from typing import Protocol

from claimcheck.models import RetrievedChunk


class Reranker(Protocol):
    def rerank(self, query: str, hits: list[RetrievedChunk], k: int) -> list[RetrievedChunk]: ...


class CrossEncoderReranker:
    def __init__(self, model_name: str):
        from sentence_transformers import CrossEncoder  # optional dependency

        self._model = CrossEncoder(model_name)

    def rerank(self, query: str, hits: list[RetrievedChunk], k: int) -> list[RetrievedChunk]:
        if not hits:
            return []
        scores = self._model.predict([(query, h.chunk.contextual_text()) for h in hits])
        for h, s in zip(hits, scores, strict=True):
            h.sources["rerank_score"] = round(float(s), 4)
            h.score = float(s)
        return sorted(hits, key=lambda h: h.score, reverse=True)[:k]


class NoopReranker:
    def rerank(self, query: str, hits: list[RetrievedChunk], k: int) -> list[RetrievedChunk]:
        return hits[:k]


def get_reranker(kind: str, model_name: str) -> Reranker:
    return CrossEncoderReranker(model_name) if kind == "cross-encoder" else NoopReranker()
