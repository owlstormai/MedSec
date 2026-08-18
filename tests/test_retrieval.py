from medsec.models import Question


def test_bm25_catches_control_identifier(pipeline):
    hits = pipeline.retriever.retrieve("How often are access rights reviewed per 164.308(a)(4)?")
    assert hits, "expected retrieval hits"
    assert hits[0][0].metadata["doc_id"] == "tiny-access"


def test_dense_catches_paraphrase(pipeline):
    # No shared keyword with the policy's "AES-256 ... at rest" phrasing beyond stems.
    hits = pipeline.retriever.retrieve("Is stored customer information protected by encryption?")
    assert any(d.metadata["doc_id"] == "tiny-enc" for d, _ in hits)


def test_scores_normalized(pipeline):
    hits = pipeline.retriever.retrieve("encryption at rest")
    assert all(0.0 <= s <= 1.0 for _, s in hits)
