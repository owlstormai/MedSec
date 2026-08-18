"""Hybrid retrieval: BM25 (lexical) + TF-IDF dense vectors, fused with RRF.

BM25 catches exact control identifiers ("164.312(a)(2)(iv)", "MFA"); the dense leg
catches paraphrase. Both are implemented on langchain-core interfaces — no service
dependencies, so tests and CI run offline. The production path (Voyage embeddings +
pgvector) plugs in behind the same Embeddings/VectorStore seams.
"""

from __future__ import annotations

import re

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class TfidfEmbeddings(Embeddings):
    """Corpus-fitted TF-IDF vectors behind the LangChain Embeddings interface.

    A deliberately boring dense leg: deterministic, offline, and good enough on a
    small policy corpus. Swap for Voyage/BGE in production via config.
    """

    def __init__(self, corpus_texts: list[str]):
        self._vec = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=1)
        self._vec.fit(corpus_texts)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._vec.transform(texts).toarray().tolist()

    def embed_query(self, text: str) -> list[float]:
        return self._vec.transform([text]).toarray()[0].tolist()

    def is_oov(self, text: str) -> bool:
        """True when the query shares no vocabulary with the corpus (zero vector).
        Guarded before cosine search — a zero vector would divide by zero."""
        return self._vec.transform([text]).nnz == 0


class HybridRetriever:
    """BM25 + dense candidates -> reciprocal rank fusion -> top-k chunks."""

    def __init__(
        self,
        chunks: list[Document],
        *,
        k_bm25: int = 8,
        k_dense: int = 8,
        k_final: int = 5,
        rrf_k: int = 60,
    ):
        self.chunks = chunks
        self.k_bm25, self.k_dense, self.k_final, self.rrf_k = k_bm25, k_dense, k_final, rrf_k
        texts = [c.page_content for c in chunks]
        self._bm25 = BM25Okapi([_tokenize(t) for t in texts])
        self._emb = TfidfEmbeddings(texts)
        self._store = InMemoryVectorStore(self._emb)
        self._store.add_documents(chunks)
        self._by_chunk_id = {c.metadata["chunk_id"]: c for c in chunks}

    def _bm25_ranked(self, query: str) -> list[str]:
        scores = self._bm25.get_scores(_tokenize(query))
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [self.chunks[i].metadata["chunk_id"] for i in order[: self.k_bm25] if scores[i] > 0]

    def _dense_ranked(self, query: str) -> list[str]:
        if self._emb.is_oov(query):
            return []
        hits = self._store.similarity_search_with_score(query, k=self.k_dense)
        return [d.metadata["chunk_id"] for d, score in hits if score > 0.01]

    def retrieve(self, query: str) -> list[tuple[Document, float]]:
        """Return top-k (chunk, fused_score) with fused_score normalized to [0, 1]."""
        fused: dict[str, float] = {}
        for ranked in (self._bm25_ranked(query), self._dense_ranked(query)):
            for rank, cid in enumerate(ranked):
                fused[cid] = fused.get(cid, 0.0) + 1.0 / (self.rrf_k + rank + 1)
        if not fused:
            return []
        top = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)[: self.k_final]
        max_possible = 2.0 / (self.rrf_k + 1)  # appears at rank 0 in both legs
        return [(self._by_chunk_id[cid], score / max_possible) for cid, score in top]
