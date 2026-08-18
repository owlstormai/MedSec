# Security Questionnaire Autoresponder — Design

**Date:** 2026-08-17 · **Status:** Approved by user · **Repo:** `medicalsecurity`

## Summary
A grounded-answer RAG system for vendor security questionnaires (HECVAT / CAIQ / HIPAA-derived).
Upload a questionnaire workbook; the system retrieves from a policy corpus, drafts each answer
with inline citations, scores its own confidence, and **abstains rather than guessing** — routing
anything it cannot ground to a human review queue. Approved answers export back into the original
workbook. Thesis: *the hard part of RAG in a regulated setting is knowing when not to answer.*

## Audiences
Forward-deployed engineers, deployment engineers, AI engineers. Domain (medical software vendor)
is a swappable config; the compliance/auditability machinery is the showcase and maps directly to
FinTech DDQ / vendor-risk work.

## Architecture
```
questionnaire.xlsx ─┐
                    ├─→ [intake] → normalize to Question rows
policy corpus ──────┴─→ [ingest] → chunk + embed → vector store
                                          │
                    per question:  [retrieve] hybrid BM25 + dense → RRF fusion
                                          ↓
                                   [draft] LLM, citations required
                                          ↓
                                   [self-check] claim-level groundedness
                                          ↓
                            confident? → auto_answered
                            marginal?  → needs_review
                            ungrounded? → abstained (+ "what we'd need")
                                          ↓
                                   [review queue] human approve/edit/reject
                                          ↓
                                   [export] → xlsx, structure preserved
```

## Stack
- Python 3.12 (uv-managed), LangChain (LCEL): EnsembleRetriever (BM25 + dense w/ RRF),
  text splitters, Document model.
- LLM providers behind a small interface: `claude` (Sonnet for drafting, Haiku for judging;
  used when `ANTHROPIC_API_KEY` present) and `offline` (deterministic extractive drafter) so
  tests/CI/demo run with zero keys and zero network.
- Dense fallback embeddings: TF-IDF vectors (scikit-learn) wrapped as a LangChain `Embeddings`
  impl; production path documented for Voyage + pgvector.
- Persistence: SQLite (runs, answers, review actions — full audit trail). Postgres/pgvector
  documented as the production path.
- API: FastAPI. UI: static, no-build-step web app served by FastAPI (modern medical aesthetic,
  responsive/phone-compatible). Next.js documented as a scale-up path.
- XLSX round-trip: openpyxl, preserving workbook structure.

## Retrieval design
Hybrid: BM25 catches exact control identifiers (`164.312(a)(1)`, `HECVAT DCTR-05`); dense catches
paraphrase. RRF fusion. Chunk metadata: `control_family`, `doc_type`, `effective_date`. Every
drafted claim must cite chunk IDs; an uncitable claim triggers abstention, not softening.

## Confidence routing
- `auto_answered`: all claims grounded, retrieval score above threshold.
- `needs_review`: grounded but marginal (low margin between top hits, partial coverage).
- `abstained`: cannot ground; answer states what evidence/policy would be needed.
Thresholds live in `config.yaml`, tuned against the golden set.

## Eval layer (CI-gated)
Golden set ~60 questions: reference answer, expected chunk IDs, and an **expected-abstain flag**
for questions the corpus genuinely cannot answer. Metrics: recall@k, MRR, citation faithfulness,
**abstention precision/recall** (headline), per-run cost & latency. GitHub Action runs evals on
every PR against `evals/thresholds.yaml` and fails on regression.

## Demo data
Questions derived from genuinely public instruments (HECVAT, CSA CAIQ, HIPAA Security Rule
§164.308–312). Policy corpus: synthetic fictional vendor ("Meridian Health Software, Inc.")
SOC2/HIPAA-style policy set, authored for this repo. Fetch scripts rather than vendoring where
redistribution terms are unclear.

## UI surfaces
1. **Intake** — upload workbook, map columns, start a run.
2. **Review queue** — per-question: draft, citations, confidence, approve/edit/reject.
3. **Dashboard** — run health, routing breakdown, eval trends.
Modern medical look: clean type, high contrast, clinical palette; responsive for phone use.

## Build phases
1. Ingest + retrieval + draft/abstain pipeline, CLI runner.
2. Eval harness + golden set + CI gate.
3. FastAPI + persistence + XLSX round-trip.
4. Web UI (intake → review → dashboard).

## Risks
- Scope (4 surfaces): mitigated by phasing; 1–2 alone are a defensible repo.
- LLM-judge drift: pinned model + fixed prompt + small human-labeled calibration set.
- Redistribution: fetch scripts, terms checked before committing any third-party file.
