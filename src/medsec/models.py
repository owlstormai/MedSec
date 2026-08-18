"""Core domain models shared across pipeline, storage, API, and evals."""
from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Route(str, Enum):
    AUTO = "auto_answered"
    REVIEW = "needs_review"
    ABSTAIN = "abstained"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    EDITED = "edited"
    REJECTED = "rejected"


class Question(BaseModel):
    question_id: str
    section: str = ""
    text: str


class Citation(BaseModel):
    marker: str                      # e.g. "C1" — referenced inline in the draft
    chunk_id: str                    # "doc-id::3"
    doc_id: str
    doc_title: str
    quote: str                       # the supporting passage shown to reviewers
    score: float                     # fused retrieval score for the source chunk


class Claim(BaseModel):
    text: str
    markers: list[str] = Field(default_factory=list)
    support: float = 0.0             # lexical/judge support in [0, 1]


class Answer(BaseModel):
    answer_id: str
    question_id: str
    section: str = ""
    question: str
    draft: str                       # empty string when abstained
    citations: list[Citation] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
    confidence: float = 0.0
    route: Route
    abstain_reason: Optional[str] = None
    retrieved_doc_ids: list[str] = Field(default_factory=list)  # top-k docs, for evals
    status: ReviewStatus = ReviewStatus.PENDING
    final_text: Optional[str] = None
    reviewer: Optional[str] = None
    reviewed_at: Optional[str] = None
