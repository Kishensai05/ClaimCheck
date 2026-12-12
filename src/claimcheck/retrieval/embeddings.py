"""Embedding backends behind one small interface, so the free local model, the Gemini API
and an offline test embedder are interchangeable."""

import hashlib
import os
import re
from typing import Protocol

import numpy as np


class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...
    def embed_query(self, text: str) -> np.ndarray: ...


def _normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-12, None)


class LocalEmbedder:
    """sentence-transformers on CPU. bge-small is ~130 MB and fast enough for a few thousand
    clauses. bge models expect an instruction prefix on queries only."""

    QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # optional dependency

        self._model = SentenceTransformer(model_name)
        self.name = model_name
        self.dim = self._model.get_sentence_embedding_dimension()

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(texts, batch_size=32, normalize_embeddings=True)

    def embed_query(self, text: str) -> np.ndarray:
        prefix = self.QUERY_PREFIX if "bge" in self.name.lower() else ""
        return self._model.encode([prefix + text], normalize_embeddings=True)[0]


class GeminiEmbedder:
    """Gemini embeddings (free tier is rate-limited; fine for one policy at a time)."""

    def __init__(self, model_name: str, dim: int = 768):
        from google import genai  # optional dependency

        self._client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.name = model_name
        self.dim = dim

    def _embed(self, texts: list[str], task: str) -> np.ndarray:
        from google.genai import types

        out = []
        for i in range(0, len(texts), 100):  # API batch limit
            resp = self._client.models.embed_content(
                model=self.name,
                contents=texts[i : i + 100],
                config=types.EmbedContentConfig(task_type=task, output_dimensionality=self.dim),
            )
            out.extend(e.values for e in resp.embeddings)
        return _normalise(np.array(out, dtype=np.float32))

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed([text], "RETRIEVAL_QUERY")[0]


class HashingEmbedder:
    """Offline feature-hashing 'embedding' of words and character trigrams.

    No semantics at all: it exists so tests and CI run without downloading a model.
    Never use it to judge retrieval quality."""

    def __init__(self, dim: int = 512):
        self.name = f"hashing-{dim}"
        self.dim = dim

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        words = re.findall(r"[a-z0-9]+", text.lower())
        grams = words + [w[i : i + 3] for w in words for i in range(max(1, len(w) - 2))]
        for g in grams:
            h = int.from_bytes(hashlib.md5(g.encode()).digest()[:4], "little")
            v[h % self.dim] += 1.0 if (h >> 31) & 1 else -1.0
        return v

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return _normalise(np.stack([self._vec(t) for t in texts]))

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([text])[0]


def get_embedder(kind: str, local_model: str, gemini_model: str) -> Embedder:
    if kind == "local":
        return LocalEmbedder(local_model)
    if kind == "gemini":
        return GeminiEmbedder(gemini_model)
    if kind == "hashing":
        return HashingEmbedder()
    raise ValueError(f"unknown embedder {kind!r}")
