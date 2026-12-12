"""Runtime settings, read from environment variables or a .env file."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CLAIMCHECK_", env_file=".env", extra="ignore")

    data_dir: Path = Path("data")

    # "local" = sentence-transformers (free, runs on CPU); "gemini" = Gemini API;
    # "hashing" = offline feature hashing, for tests and CI only (poor quality).
    embedder: Literal["local", "gemini", "hashing"] = "local"
    local_embed_model: str = "BAAI/bge-small-en-v1.5"
    gemini_embed_model: str = "gemini-embedding-001"

    # "cross-encoder" = local bge reranker; "none" = keep the hybrid ranking as is.
    reranker: Literal["cross-encoder", "none"] = "cross-encoder"
    rerank_model: str = "BAAI/bge-reranker-base"

    # Chunking
    max_chunk_chars: int = 1600
    chunk_overlap_chars: int = 200

    # Retrieval
    candidates_per_retriever: int = 25
    rrf_k: int = 60
    top_k: int = 5

    @property
    def index_dir(self) -> Path:
        return self.data_dir / "index"


settings = Settings()
