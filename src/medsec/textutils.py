"""Small lexical utilities shared by drafting, groundedness, and retrieval."""
from __future__ import annotations

import re

_SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])")
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")

STOPWORDS = frozenset(
    """a an and are as at be been by can could do does for from has have how in is it its
    of on or our shall should that the their there these this to was we what when where
    which who will with within would you your please describe provide dos don if any all
    such may must upon per via i.e e.g etc""".split()
)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT_RE.split(text.strip()) if s.strip()]


def content_tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1}


def support(claim: str, evidence: str) -> float:
    """Fraction of a claim's content tokens present in the evidence text.

    Containment, not Jaccard: evidence chunks are much longer than claims, and we
    care whether the claim is covered — not whether the chunk says anything extra.
    """
    ct = content_tokens(claim)
    if not ct:
        return 0.0
    return len(ct & content_tokens(evidence)) / len(ct)
