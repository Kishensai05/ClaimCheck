from claimcheck.models import Chunk
from claimcheck.retrieval.hybrid import reciprocal_rank_fusion


def _c(i):
    return Chunk(
        chunk_id=f"d:{i}", doc_id="d", doc_title="D", page_start=1, page_end=1, text=str(i)
    )


def test_rrf_rewards_agreement_between_retrievers():
    a, b, c = _c(1), _c(2), _c(3)
    fused = reciprocal_rank_fusion({"bm25": [a, b], "dense": [c, b]})
    assert fused[0].chunk.chunk_id == "d:2"  # 2nd in both beats 1st in one
    assert fused[0].sources == {"bm25": 2, "dense": 2}


def test_keyword_queries_hit_the_right_clause(index):
    cases = {
        "Excl08 cosmetic surgery": "Excl08",
        "waiting period for cataract surgery": "4.2",
        "co-payment for senior citizens aged 61": "6.1",
        "room rent limit per day": "3.1.1",
        "how many days to submit reimbursement documents": "7.2",
    }
    for query, expected in cases.items():
        top3 = [h.chunk.clause_id for h in index.search(query, top_k=3)]
        assert expected in top3, f"{query!r} -> {top3}"


def test_doc_filter(index, sample_pdf):
    index.ingest_pdf(sample_pdf, "Other Policy", doc_id="other")
    hits = index.search("room rent", doc_ids=["other"], top_k=5)
    assert hits and all(h.chunk.doc_id == "other" for h in hits)


def test_reingest_replaces_not_duplicates(index, sample_pdf):
    before = len(index.chunks("demo"))
    index.ingest_pdf(sample_pdf, "Demo Health Policy", doc_id="demo")
    hits = index.search("cataract", doc_ids=["demo"], top_k=50)
    ids = [h.chunk.chunk_id for h in hits]
    assert len(ids) == len(set(ids)) and len(index.chunks("demo")) == before
