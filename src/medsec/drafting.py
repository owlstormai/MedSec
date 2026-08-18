"""Answer drafting. Two providers behind one seam:

- OfflineDrafter: deterministic extractive composer. Selects the most relevant
  sentences from retrieved chunks and cites each one. Zero keys, zero network —
  this is what tests, CI, and the default demo run.
- ClaudeDrafter: generative drafting with mandatory inline citations, used when
  ANTHROPIC_API_KEY is present. Same output shape, same downstream checks.

Either way, every sentence in a draft must carry a [Cn] marker; the groundedness
gate treats an uncited or unsupported claim as a reason to route away from auto.
"""

from __future__ import annotations

import re

from langchain_core.documents import Document

from .models import Citation
from .textutils import Idf, sentences, support

_HEADING_LINE = re.compile(r"^(?:#{1,6}\s+.*|(?:[0-9.]+\s+)?[A-Z][\w ,/&\-]{0,70})$")


def _prose_only(chunk_text: str) -> str:
    """Drop heading lines (markdown or bare title-case) so extractive drafts
    never open with a stray section title glued to a sentence."""
    kept = [
        ln for ln in chunk_text.splitlines() if ln.strip() and not _HEADING_LINE.match(ln.strip())
    ]
    return " ".join(kept)


def _mk_citations(hits: list[tuple[Document, float]]) -> list[Citation]:
    return [
        Citation(
            marker=f"C{i + 1}",
            chunk_id=doc.metadata["chunk_id"],
            doc_id=doc.metadata["doc_id"],
            doc_title=doc.metadata["doc_title"],
            quote="",  # filled with the exact supporting passage by the drafter
            score=round(score, 4),
        )
        for i, (doc, score) in enumerate(hits)
    ]


class OfflineDrafter:
    def __init__(self, idf: Idf, *, max_claims: int = 3, sentence_relevance_floor: float = 0.25):
        self.idf = idf
        self.max_claims = max_claims
        self.floor = sentence_relevance_floor

    def draft(
        self, question: str, hits: list[tuple[Document, float]]
    ) -> tuple[str, list[Citation]]:
        """Compose an extractive, citation-marked draft. Empty draft => nothing groundable."""
        citations = _mk_citations(hits)
        prof = self.idf.profile(question)
        if not prof.weights:
            return "", []
        distinctive = prof.distinctive(top_n=3)
        # Score every sentence in every retrieved chunk against the question,
        # weighting rare question terms far above generic ones.
        scored: list[tuple[float, str, Citation]] = []
        for cit, (doc, _) in zip(citations, hits, strict=True):
            for sent in sentences(_prose_only(doc.page_content)):
                if len(sent) < 25:
                    continue
                if not (prof.covered([sent]) & distinctive):
                    continue  # a sentence covering none of the question's key terms is noise
                overlap = prof.coverage([sent])
                if overlap >= self.floor:
                    scored.append((overlap, sent, cit))
        if not scored:
            return "", []
        scored.sort(key=lambda t: t[0], reverse=True)
        # Keep the top claims, at most one sentence repeated nowhere, max 2 per doc.
        picked: list[tuple[str, Citation]] = []
        per_doc: dict[str, int] = {}
        seen: set[str] = set()
        for _, sent, cit in scored:
            if sent in seen or per_doc.get(cit.doc_id, 0) >= 2:
                continue
            picked.append((sent, cit))
            seen.add(sent)
            per_doc[cit.doc_id] = per_doc.get(cit.doc_id, 0) + 1
            if len(picked) >= self.max_claims:
                break
        used = []
        parts = []
        for sent, cit in picked:
            parts.append(f"{sent.rstrip('.')} [{cit.marker}].")
            if cit.marker not in {c.marker for c in used}:
                cit.quote = sent if not cit.quote else cit.quote
                used.append(cit)
        return " ".join(parts), used


CLAUDE_SYSTEM = """You draft vendor responses to security questionnaires for Meridian Health \
Software, Inc. Answer ONLY from the numbered context passages. After every sentence, cite the \
passage(s) supporting it like [C1] or [C1][C3]. If the context does not contain the answer, \
reply with exactly: INSUFFICIENT_EVIDENCE. Never speculate, never use outside knowledge. \
Be concise: 1-3 sentences."""


class ClaudeDrafter:
    def __init__(self, model: str = "claude-sonnet-5", *, max_claims: int = 3, **_):
        from langchain_anthropic import ChatAnthropic  # optional dependency

        self._llm = ChatAnthropic(model=model, max_tokens=400, temperature=0)
        self.max_claims = max_claims

    def draft(
        self, question: str, hits: list[tuple[Document, float]]
    ) -> tuple[str, list[Citation]]:
        citations = _mk_citations(hits)
        context = "\n\n".join(
            f"[{c.marker}] ({c.doc_title})\n{doc.page_content}"
            for c, (doc, _) in zip(citations, hits, strict=True)
        )
        msg = self._llm.invoke(
            [("system", CLAUDE_SYSTEM), ("human", f"Context:\n{context}\n\nQuestion: {question}")]
        )
        text = msg.content if isinstance(msg.content, str) else str(msg.content)
        if "INSUFFICIENT_EVIDENCE" in text:
            return "", []
        used = [c for c in citations if f"[{c.marker}]" in text]
        for c in used:  # attach best supporting sentence as the reviewer-facing quote
            doc = next(d for d, _ in hits if d.metadata["chunk_id"] == c.chunk_id)
            best = max(sentences(doc.page_content), key=lambda s: support(s, text), default="")
            c.quote = best
        return text, used


def make_drafter(provider: str, cfg: dict, idf: Idf):
    d = cfg.get("drafting", {})
    if provider == "claude":
        return ClaudeDrafter(max_claims=d.get("max_claims", 3))
    return OfflineDrafter(
        idf,
        max_claims=d.get("max_claims", 3),
        sentence_relevance_floor=d.get("sentence_relevance_floor", 0.25),
    )
