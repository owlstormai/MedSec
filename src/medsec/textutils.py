"""Lexical analysis shared by drafting, groundedness, and retrieval.

The centerpiece is gap-term detection: deciding whether a question term the
corpus has never seen is the *subject* of the question (FedRAMP, ISO 27001 —
must abstain) or conversational scaffolding ("walk us through" — should still
draft and route to review). Offline heuristics stand in for what a production
deployment would get from real embeddings; the seams are identical.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

_SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])")
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.\-]*")

STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "by",
        "can",
        "could",
        "do",
        "does",
        "for",
        "from",
        "has",
        "have",
        "how",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "our",
        "shall",
        "should",
        "that",
        "the",
        "their",
        "there",
        "these",
        "this",
        "to",
        "was",
        "we",
        "what",
        "when",
        "where",
        "which",
        "who",
        "will",
        "with",
        "within",
        "would",
        "you",
        "your",
        "please",
        "describe",
        "provide",
        "dos",
        "don",
        "if",
        "any",
        "all",
        "such",
        "may",
        "must",
        "upon",
        "per",
        "via",
        "i.e",
        "e.g",
        "etc",
        "why",
        "whom",
        "whose",
        "detail",
        "details",
        "explain",
        "specify",
        "indicate",
        "list",
        "tell",
        "walk",
        "story",
        "happens",
        "often",
        "frequently",
        "quickly",
        "long",
        "many",
        "much",
        "minimum",
        "maximum",
        "currently",
        "ever",
        "also",
        "both",
        "each",
        "either",
        "ensure",
        "ensures",
        "ensured",
        "conduct",
        "conducted",
        "perform",
        "performed",
        "required",
        "require",
        "frequency",
        "us",
        "through",
        "about",
        "regarding",
        "towards",
        "toward",
        "frame",
        "gain",
        "later",
        "number",
        "relationship",
        "various",
        "applicable",
        "appropriate",
        "relevant",
        "robust",
        "comprehensive",
        "related",
        "obtain",
        "receive",
        "reduce",
    ]
)

# Tiny bridge for questionnaire jargon whose corpus counterpart is a different
# word entirely. Deliberately short — real embeddings make this table obsolete.
SYNONYMS = {"uptime": "availability", "downtime": "availability", "resilience": "recovery"}

# Questionnaire control-ID labels ("EKM-01:", "IAM-04.") name the row, not the
# topic — strip them before relevance gating (retrieval keeps the full text).
_CONTROL_ID_RE = re.compile(r"^\s*[A-Z]{2,6}[-_ ]?\d+(?:\.\d+)*\s*[:.\-\u2013]\s*")

# Surface forms that read as named entities / standards: acronyms, digit-bearing
# identifiers, CamelCase.
_ENTITY_SURFACE_RE = re.compile(
    r"^(?:[A-Z]{2,}[A-Za-z0-9.\-]*|\w*\d[\w.\-]*|[A-Z][a-z]+[A-Z][A-Za-z]*)$"
)

_PREFIX_LEN = 5  # "notifi(ed|cation)", "encrypt(s|ed|ion)" — cheap morphology folding


def strip_control_label(question: str) -> str:
    return _CONTROL_ID_RE.sub("", question)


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


def _prefix(t: str) -> str:
    return t[:_PREFIX_LEN]


def _variants(t: str) -> list[str]:
    """Cheap morphology folds: tiered->tier, hours->hour, scans->scan.

    Ordered by priority (exact form first) — lookup takes the first hit, so the
    order must be deterministic, never set-iteration order.
    """
    out = [t, t + "s"]
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            out.append(t[: -len(suf)])
    seen: set[str] = set()
    return [v for v in out if not (v in seen or seen.add(v))]


@dataclass
class QuestionProfile:
    """A gated question, analyzed against the corpus vocabulary."""

    topical: dict[str, float] = field(
        default_factory=dict
    )  # token -> idf weight (in-vocab, incl. folded forms)
    gap_terms: dict[str, float] = field(
        default_factory=dict
    )  # OOV subject terms -> max weight (uncoverable)
    scaffolding: set[str] = field(default_factory=set)  # OOV phrasing noise, excluded from scoring
    entity_gaps: set[str] = field(
        default_factory=set
    )  # gap terms whose surface reads as a named standard

    @property
    def weights(self) -> dict[str, float]:
        return {**self.topical, **self.gap_terms}

    def distinctive(self, top_n: int = 2) -> set[str]:
        ranked = sorted(self.weights, key=self.weights.get, reverse=True)
        return set(ranked[:top_n])

    def covered(self, evidence_texts: list[str]) -> set[str]:
        ev: set[str] = set()
        for text in evidence_texts:
            ev |= content_tokens(text)
        ev_prefixes = {_prefix(t) for t in ev}
        return {t for t in self.topical if (set(_variants(t)) & ev) or _prefix(t) in ev_prefixes}

    def coverage(self, evidence_texts: list[str]) -> float:
        """IDF-weighted coverage. Gap terms sit in the denominator and can never
        be covered — an uncoverable subject sinks confidence by construction."""
        total = sum(self.weights.values())
        if not total:
            return 0.0
        # sorted(): float summation order must not depend on set iteration order,
        # which varies with per-process hash randomization and made evals flaky.
        cov = self.covered(evidence_texts)
        return sum(self.topical[t] for t in sorted(cov)) / total

    def uncovered(self, evidence_texts: list[str]) -> list[str]:
        cov = self.covered(evidence_texts)
        missing = {t: w for t, w in self.weights.items() if t not in cov}
        return sorted(
            missing, key=lambda t: (-missing[t], t)
        )  # weight desc, then alpha: stable output


class Idf:
    """Corpus-wide inverse document frequency plus question profiling."""

    def __init__(self, corpus_texts: list[str]):
        self._n = len(corpus_texts)
        self._df: dict[str, int] = {}
        for text in corpus_texts:
            for t in content_tokens(text):
                self._df[t] = self._df.get(t, 0) + 1
        self._prefixes: dict[str, int] = {}  # prefix -> max df among tokens sharing it
        for t, df in self._df.items():
            p = _prefix(t)
            self._prefixes[p] = max(self._prefixes.get(p, 0), df)
        self._max_weight = math.log(self._n + 1) + 1.0

    def _lookup_df(self, token: str) -> int | None:
        token = SYNONYMS.get(token, token)
        for v in _variants(token):
            if v in self._df:
                return self._df[v]
        return self._prefixes.get(_prefix(token))  # morphology fold: notified ~ notification

    def weight_of_df(self, df: int) -> float:
        return math.log((self._n + 1) / (df + 1)) + 1.0

    def profile(self, question: str) -> QuestionProfile:
        """Classify each question term: topical (in corpus vocabulary, possibly via
        prefix fold), gap entity (OOV subject — surface reads as a named standard,
        or sits adjacent to a strongly topical term), or scaffolding (OOV phrasing).
        """
        prof = QuestionProfile()
        words = _WORD_RE.findall(question)
        toks: list[str] = []
        surface_entity: dict[str, bool] = {}
        for w in words:
            entity = bool(_ENTITY_SURFACE_RE.match(w))
            # Hyphenated words split into parts ("risk-tiered" -> risk, tiered) so
            # they tokenize the same way the corpus does; each part inherits the
            # surface-entity flag of the whole word ("AES-256" -> aes, 256).
            # _TOKEN_RE keeps dotted identifiers ("164.308") whole, matching how
            # the corpus itself was tokenized.
            for part in _TOKEN_RE.findall(w.lower()):
                if part in STOPWORDS or len(part) < 2:
                    continue
                toks.append(part)
                surface_entity[part] = surface_entity.get(part, False) or entity
        oov: list[int] = []
        for i, t in enumerate(toks):
            df = self._lookup_df(t)
            if df is not None:
                prof.topical[t] = self.weight_of_df(df)
            else:
                oov.append(i)
        median_w = sorted(prof.topical.values())[len(prof.topical) // 2] if prof.topical else 0.0
        for i in oov:
            t = toks[i]
            neighbors = [toks[j] for j in (i - 1, i + 1) if 0 <= j < len(toks)]
            near_topical = any(prof.topical.get(nb, 0.0) > median_w for nb in neighbors)
            near_oov = any(self._lookup_df(nb) is None for nb in neighbors)
            if surface_entity[t] or near_topical or near_oov:
                prof.gap_terms[t] = self._max_weight
                if surface_entity[t]:
                    prof.entity_gaps.add(t)
            else:
                prof.scaffolding.add(t)
        return prof
