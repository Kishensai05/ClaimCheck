import pytest

from claimcheck.config import Settings
from claimcheck.ingest.sample_policy import build_sample_policy
from claimcheck.retrieval.embeddings import HashingEmbedder
from claimcheck.retrieval.index import PolicyIndex
from claimcheck.retrieval.reranker import NoopReranker


@pytest.fixture(scope="session")
def sample_pdf(tmp_path_factory):
    return build_sample_policy(tmp_path_factory.mktemp("pdf") / "sample_policy.pdf")


@pytest.fixture
def index(tmp_path, sample_pdf):
    """Offline index: hashing embedder + no reranker, so tests never download models."""
    s = Settings(data_dir=tmp_path, embedder="hashing", reranker="none")
    idx = PolicyIndex(s, embedder=HashingEmbedder(), reranker=NoopReranker(), in_memory=True)
    idx.ingest_pdf(sample_pdf, "Demo Health Policy", doc_id="demo")
    yield idx
    idx.close()
