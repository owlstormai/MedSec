"""Claim-level groundedness gate and confidence routing.

The draft is split into claims (sentences). Every claim must (a) carry at least
one citation marker and (b) be lexically supported by the cited chunk. From claim
support, retrieval strength, and question coverage we compute a confidence score
and route: auto_answered / needs_review / abstained. An uncitable claim is never
softened — it pushes the answer toward review or abstention.
"""

from __future__ import annotations

import re

from langchain_core.documents import Document

from .models import Citation, Claim, Route
from .textutils import Idf, sentences, support

_MARKER_RE = re.compile(r"\[(C\d+)\]")


def extract_claims(
    draft: str, citations: list[Citation], chunk_texts: dict[str, str]
) -> list[Claim]:
    by_marker = {c.marker: c for c in citations}
    claims = []
    for sent in sentences(draft):
        markers = _MARKER_RE.findall(sent)
        bare = _MARKER_RE.sub("", sent).strip(" .")
        if not bare:
            # marker-only fragment (e.g. a drafter wrote "sentence. [C1]"):
            # the markers belong to the preceding claim.
            if claims and markers:
                claims[-1].markers.extend(m for m in markers if m not in claims[-1].markers)
            continue
        best = 0.0
        for m in markers:
            cit = by_marker.get(m)
            if cit:
                best = max(best, support(bare, chunk_texts.get(cit.chunk_id, "")))
        claims.append(Claim(text=bare, markers=markers, support=round(best, 4)))
    # re-score any claim that inherited markers from a trailing fragment
    for c in claims:
        if c.markers and c.support == 0.0:
            c.support = round(
                max(
                    (
                        support(c.text, chunk_texts.get(by_marker[m].chunk_id, ""))
                        for m in c.markers
                        if m in by_marker
                    ),
                    default=0.0,
                ),
                4,
            )
    return claims


def score_and_route(
    question: str,
    draft: str,
    citations: list[Citation],
    hits: list[tuple[Document, float]],
    cfg: dict,
    idf: Idf,
) -> tuple[list[Claim], float, Route, str | None]:
    r = cfg["routing"]
    chunk_texts = {d.metadata["chunk_id"]: d.page_content for d, _ in hits}
    cited_texts = [chunk_texts[c.chunk_id] for c in citations if c.chunk_id in chunk_texts]

    claims = extract_claims(draft, citations, chunk_texts)
    grounded = [c for c in claims if c.support >= r["claim_support_floor"] and c.markers]

    if not draft or not grounded:
        reason = _abstain_reason(question, cited_texts or [d.page_content for d, _ in hits], idf)
        return claims, 0.0, Route.ABSTAIN, reason

    prof = idf.profile(question)
    mean_support = sum(c.support for c in grounded) / len(grounded)
    strength = max((s for _, s in hits), default=0.0)
    coverage = prof.coverage(cited_texts)
    # Coverage is the primary signal: an answer that does not address the
    # question's distinctive vocabulary cannot be confident, however fluent.
    confidence = round(coverage * (0.6 + 0.25 * strength + 0.15 * mean_support), 4)

    covered = prof.covered(cited_texts)
    distinctive = prof.distinctive(top_n=2)
    gate_ok = bool(distinctive & covered)
    # A named standard the corpus has never seen (FedRAMP, ISO 27001, SOC 1)
    # cannot be answered from it, whatever else the draft covers. Abstain.
    if prof.entity_gaps:
        return claims, confidence, Route.ABSTAIN, _abstain_reason(question, cited_texts, idf)

    if confidence < r["review_threshold"] or (not gate_ok and confidence < r["auto_threshold"]):
        return claims, confidence, Route.ABSTAIN, _abstain_reason(question, cited_texts, idf)
    if not gate_ok or prof.gap_terms or any(c.support < r["claim_support_floor"] for c in claims):
        return claims, min(confidence, r["auto_threshold"] - 0.01), Route.REVIEW, None
    if confidence >= r["auto_threshold"]:
        return claims, confidence, Route.AUTO, None
    return claims, confidence, Route.REVIEW, None


def _abstain_reason(question: str, evidence: list[str], idf: Idf) -> str:
    gaps = idf.profile(question).uncovered(evidence)
    shown = ", ".join(gaps[:6]) if gaps else "the requested control"
    return (
        f"No policy coverage found for: {shown}. "
        "Needed evidence: a policy or attestation section that explicitly addresses this control. "
        "Routed to a human rather than guessing."
    )
