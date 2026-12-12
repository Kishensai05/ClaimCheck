"""Keyword retrieval. Insurance questions are full of exact terms that dense embeddings
blur together: 'Excl03', 'ICU', 'PED', 'co-payment', '24 months'. BM25 catches them."""

import re

from rank_bm25 import BM25Okapi

from claimcheck.models import Chunk

_STOP = set(
    [
        "a",
        "an",
        "the",
        "of",
        "to",
        "in",
        "on",
        "for",
        "and",
        "or",
        "is",
        "are",
        "be",
        "by",
        "with",
        "as",
        "at",
        "from",
        "this",
        "that",
        "any",
        "shall",
        "will",
        "such",
        "which",
        "under",
        "it",
        "its",
        "if",
        "not",
        "no",
    ]
)


def tokenize(text: str) -> list[str]:
    text = text.lower().replace("co-pay", "copay")
    return [t for t in re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", text) if t not in _STOP]


class BM25Index:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._bm25 = BM25Okapi([tokenize(c.contextual_text()) for c in chunks]) if chunks else None

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        if not self._bm25:
            return []
        scores = self._bm25.get_scores(tokenize(query))
        order = scores.argsort()[::-1][:k]
        return [(self.chunks[i], float(scores[i])) for i in order if scores[i] > 0]
