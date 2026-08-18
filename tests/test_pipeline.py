from medsec.models import Question, Route


def _answer(pipeline, text):
    return pipeline.answer(Question(question_id="T1", section="Test", text=text))


def test_direct_fact_is_answered_with_citations(pipeline):
    a = _answer(pipeline, "Is customer data encrypted at rest, and with what algorithm?")
    assert a.route in (Route.AUTO, Route.REVIEW)
    assert a.citations, "grounded answers must cite"
    assert "AES-256" in a.draft
    assert all(f"[{c.marker}]" in a.draft for c in a.citations)


def test_uncovered_topic_abstains(pipeline):
    a = _answer(
        pipeline,
        "Do you hold FedRAMP authorization and quantum-resistant cryptography certifications?",
    )
    assert a.route == Route.ABSTAIN
    assert a.abstain_reason and "human" in a.abstain_reason
    assert a.citations == []


def test_every_claim_carries_a_marker(pipeline):
    a = _answer(pipeline, "Is multi-factor authentication required for staff?")
    assert a.route != Route.ABSTAIN
    assert a.claims
    assert all(c.markers for c in a.claims)


def test_confidence_bounds(pipeline):
    for q in (
        "Is data encrypted in transit?",
        "Describe your interplanetary disaster recovery site.",
    ):
        a = _answer(pipeline, q)
        assert 0.0 <= a.confidence <= 1.0
