"""Per-question orchestration: retrieve -> draft -> groundedness gate -> route."""

from __future__ import annotations

import time
import uuid
from pathlib import Path

from .config import load_config, resolve_provider
from .drafting import make_drafter
from .groundedness import score_and_route
from .ingest import load_corpus
from .models import Answer, Question, Route
from .retrieval import HybridRetriever
from .textutils import SYNONYMS, Idf, strip_control_label


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class Pipeline:
    """Build once per corpus; answer many questions."""

    def __init__(self, corpus_dir: Path, cfg: dict | None = None):
        self.cfg = cfg or load_config()
        self.provider = resolve_provider(self.cfg)
        r = self.cfg["retrieval"]
        chunks = load_corpus(corpus_dir)
        self.retriever = HybridRetriever(
            chunks,
            k_bm25=r["k_bm25"],
            k_dense=r["k_dense"],
            k_final=r["k_final"],
            rrf_k=r["rrf_k"],
        )
        self.idf = Idf([c.page_content for c in chunks])
        self.drafter = make_drafter(self.provider, self.cfg, self.idf)

    def answer(self, q: Question) -> Answer:
        query = q.text + " " + " ".join(SYNONYMS[t] for t in SYNONYMS if t in q.text.lower())
        hits = self.retriever.retrieve(
            query
        )  # full text + synonym bridge (BM25 can use real § citations)
        gated = strip_control_label(q.text)  # gating/drafting sees the topic, not the row label
        draft, citations = self.drafter.draft(gated, hits) if hits else ("", [])
        claims, confidence, route, reason = score_and_route(
            gated, draft, citations, hits, self.cfg, self.idf
        )
        return Answer(
            answer_id=_new_id("a"),
            question_id=q.question_id,
            section=q.section,
            question=q.text,
            draft=draft,
            citations=citations if route != Route.ABSTAIN else [],
            claims=claims,
            confidence=confidence,
            route=route,
            abstain_reason=reason,
            retrieved_doc_ids=list(dict.fromkeys(d.metadata["doc_id"] for d, _ in hits)),
        )

    def run(self, questions: list[Question]) -> tuple[list[Answer], int]:
        t0 = time.perf_counter()
        answers = [self.answer(q) for q in questions]
        return answers, int((time.perf_counter() - t0) * 1000)
