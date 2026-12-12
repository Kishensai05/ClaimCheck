"""Dense retrieval with Qdrant in embedded (local-file) mode: no server to run now,
and the same code points at a Qdrant container later by changing one argument."""

import uuid
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

from claimcheck.models import Chunk

COLLECTION = "clauses"


def _point_id(chunk_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


class VectorStore:
    def __init__(self, path: Path | None, dim: int):
        self.client = QdrantClient(path=str(path)) if path else QdrantClient(location=":memory:")
        if not self.client.collection_exists(COLLECTION):
            self.client.create_collection(
                COLLECTION,
                vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE),
            )
        else:
            existing = self.client.get_collection(COLLECTION).config.params.vectors.size
            if existing != dim:
                raise ValueError(
                    f"index was built with {existing}-dim embeddings, current embedder gives "
                    f"{dim}. Re-ingest with --rebuild after changing the embedder."
                )

    def upsert(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        self.client.upsert(
            COLLECTION,
            points=[
                models.PointStruct(
                    id=_point_id(c.chunk_id), vector=v.tolist(), payload=c.model_dump()
                )
                for c, v in zip(chunks, vectors, strict=True)
            ],
        )

    def delete_doc(self, doc_id: str) -> None:
        self.client.delete(COLLECTION, points_selector=self._doc_filter([doc_id]))

    def search(self, vector: np.ndarray, k: int, doc_ids: list[str] | None = None):
        hits = self.client.query_points(
            COLLECTION,
            query=vector.tolist(),
            limit=k,
            query_filter=self._doc_filter(doc_ids) if doc_ids else None,
            with_payload=True,
        ).points
        return [(Chunk(**h.payload), float(h.score)) for h in hits]

    @staticmethod
    def _doc_filter(doc_ids: list[str]) -> models.Filter:
        return models.Filter(
            must=[models.FieldCondition(key="doc_id", match=models.MatchAny(any=doc_ids))]
        )

    def close(self) -> None:
        self.client.close()
