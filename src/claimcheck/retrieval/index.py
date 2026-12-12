"""PolicyIndex: ingest PDFs and search them. This is the single entry point the agent's
retrieval tool will call."""

import re
import shutil
from pathlib import Path

from claimcheck.config import Settings
from claimcheck.ingest.chunker import chunk_lines
from claimcheck.ingest.pdf_parser import extract_lines
from claimcheck.models import Chunk, RetrievedChunk
from claimcheck.retrieval.bm25 import BM25Index
from claimcheck.retrieval.embeddings import Embedder, get_embedder
from claimcheck.retrieval.hybrid import reciprocal_rank_fusion
from claimcheck.retrieval.reranker import Reranker, get_reranker
from claimcheck.retrieval.vector_store import VectorStore


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "doc"


class PolicyIndex:
    def __init__(
        self,
        settings: Settings,
        embedder: Embedder | None = None,
        reranker: Reranker | None = None,
        in_memory: bool = False,
    ):
        self.s = settings
        self.embedder = embedder or get_embedder(
            settings.embedder, settings.local_embed_model, settings.gemini_embed_model
        )
        self.reranker = reranker or get_reranker(settings.reranker, settings.rerank_model)
        self.root = settings.index_dir
        self.chunks_dir = self.root / "chunks"
        self.chunks_dir.mkdir(parents=True, exist_ok=True)
        self.store = VectorStore(None if in_memory else self.root / "qdrant", self.embedder.dim)
        self._chunks: dict[str, list[Chunk]] = self._load_chunks()
        self._bm25_cache: dict[tuple[str, ...], BM25Index] = {}

    # ---------- ingestion ----------

    def ingest_pdf(
        self, pdf_path: str | Path, title: str, doc_id: str | None = None
    ) -> list[Chunk]:
        doc_id = doc_id or slugify(title)
        lines = extract_lines(pdf_path)
        if not lines:
            raise ValueError(f"No text found in {pdf_path}. Is it a scanned PDF? (OCR comes later)")
        chunks = chunk_lines(
            lines, doc_id, title, self.s.max_chunk_chars, self.s.chunk_overlap_chars
        )
        self.remove(doc_id)
        vectors = self.embedder.embed_documents([c.contextual_text() for c in chunks])
        self.store.upsert(chunks, vectors)
        with open(self.chunks_dir / f"{doc_id}.jsonl", "w") as f:
            for c in chunks:
                f.write(c.model_dump_json() + "\n")
        self._chunks[doc_id] = chunks
        self._bm25_cache.clear()
        return chunks

    def remove(self, doc_id: str) -> None:
        self.store.delete_doc(doc_id)
        (self.chunks_dir / f"{doc_id}.jsonl").unlink(missing_ok=True)
        self._chunks.pop(doc_id, None)
        self._bm25_cache.clear()

    def documents(self) -> dict[str, str]:
        return {doc_id: chunks[0].doc_title for doc_id, chunks in self._chunks.items() if chunks}

    def chunks(self, doc_id: str) -> list[Chunk]:
        return self._chunks.get(doc_id, [])

    # ---------- search ----------

    def search(
        self, query: str, doc_ids: list[str] | None = None, top_k: int | None = None
    ) -> list[RetrievedChunk]:
        doc_ids = sorted(doc_ids or self._chunks)
        n = self.s.candidates_per_retriever
        bm25_hits = [c for c, _ in self._bm25(doc_ids).search(query, n)]
        dense_hits = [c for c, _ in self.store.search(self.embedder.embed_query(query), n, doc_ids)]
        fused = reciprocal_rank_fusion({"bm25": bm25_hits, "dense": dense_hits}, k=self.s.rrf_k)
        return self.reranker.rerank(query, fused[: 2 * n], top_k or self.s.top_k)

    def _bm25(self, doc_ids: list[str]) -> BM25Index:
        key = tuple(doc_ids)
        if key not in self._bm25_cache:
            self._bm25_cache[key] = BM25Index([c for d in doc_ids for c in self._chunks.get(d, [])])
        return self._bm25_cache[key]

    def _load_chunks(self) -> dict[str, list[Chunk]]:
        out = {}
        for path in sorted(self.chunks_dir.glob("*.jsonl")):
            with open(path) as f:
                out[path.stem] = [Chunk.model_validate_json(line) for line in f if line.strip()]
        return out

    def close(self) -> None:
        self.store.close()

    @staticmethod
    def wipe(settings: Settings) -> None:
        shutil.rmtree(settings.index_dir, ignore_errors=True)
