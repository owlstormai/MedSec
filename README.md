# medsec — Security Questionnaire Autoresponder

**Grounded-answer RAG for vendor security questionnaires: cites or abstains, never guesses.**

Sales teams at B2B software vendors lose weeks to security questionnaires — HECVAT, CAIQ,
HIPAA due-diligence, customer DDQs. The tempting fix is "let an LLM fill it in." The
responsible fix is a system that **only answers what it can prove from your policy corpus,
cites the exact passage for every claim, and routes everything else to a human.**

> The hard part of RAG in a regulated setting is knowing when *not* to answer.

![build phases](docs/diagrams/build-phases.svg)

## What it does

1. **Intake** — upload a questionnaire workbook (`.xlsx`), map its columns.
2. **Retrieve** — hybrid BM25 + dense retrieval with reciprocal-rank fusion over a chunked
   policy corpus. BM25 catches exact control identifiers (`164.312(a)(2)(iv)`); the dense
   leg catches paraphrase.
3. **Draft** — every sentence must carry an inline citation `[C1]` back to a specific chunk.
4. **Gate** — a claim-level groundedness check scores each sentence against its cited
   evidence. Confidence routes the answer:
   - `auto_answered` — fully grounded, high confidence
   - `needs_review` — grounded but marginal → human review queue
   - `abstained` — cannot be grounded → states what evidence would be needed
5. **Review** — approve / edit / reject in a web UI; every action lands in an audit trail.
6. **Export** — answers written back into the original workbook, plus a `Provenance` sheet
   with routes, confidence, citations, and reviewer identity.

## Why the abstention gate is the point

Most portfolio RAG projects demo the happy path. This repo gates CI on the unhappy one:
the golden set includes questions the corpus *deliberately cannot answer* (FedRAMP, EU data
residency, cyber insurance…), and the eval harness measures **abstention precision/recall**
alongside `recall@5`, MRR, and citation faithfulness. A PR that makes the system start
guessing fails the build.

## Quickstart (no API keys required)

```bash
uv venv --python 3.12 && uv pip install -e ".[dev]"
.venv/bin/python scripts/make_questionnaire.py   # build the sample questionnaire
.venv/bin/medsec run                              # answer it from the terminal
.venv/bin/medsec serve                            # web UI at http://127.0.0.1:8077
.venv/bin/python -m pytest tests/ -q              # unit tests
.venv/bin/python evals/run_evals.py               # eval gates
```

Runs fully offline by default: a deterministic extractive drafter and TF-IDF dense
embeddings mean tests, CI, and the demo need zero keys and zero network. Set
`ANTHROPIC_API_KEY` and the drafter upgrades to Claude (`provider: auto` in `config.yaml`)
behind the same citation-and-abstention gates.

## Architecture

```
questionnaire.xlsx ─┐
                    ├─→ intake → Question rows
policy corpus ──────┴─→ ingest → chunk + embed
                                    │
              per question:  hybrid retrieve (BM25 + dense → RRF)
                                    ↓
                             draft (citations mandatory)
                                    ↓
                             claim-level groundedness gate
                                    ↓
                  auto_answered · needs_review · abstained
                                    ↓
                             review queue (audit trail)
                                    ↓
                             export .xlsx + Provenance
```

| Concern | Demo implementation | Production path |
|---|---|---|
| Dense embeddings | TF-IDF (deterministic, offline) | Voyage / BGE |
| Vector store | LangChain `InMemoryVectorStore` | Postgres + pgvector |
| Drafting LLM | Extractive composer | Claude Sonnet (`pip install -e ".[claude]"`) |
| Persistence | SQLite | Postgres |

The seams are LangChain interfaces (`Embeddings`, `VectorStore`, one drafter protocol), so
each swap is a config change, not a rewrite.

## Demo data

Fictional vendor **Meridian Health Software, Inc.** — 11 synthetic policy documents
(encryption, access control, incident response, BC/DR, SDLC, vendor management, HIPAA
program…). Question phrasings follow public instruments (HECVAT / CAIQ / HIPAA Security
Rule styles) but all text here is original. The corpus has deliberate gaps to exercise
abstention. Swap `data/corpus/` for your own policies and it's your questionnaire assistant.

## Repo map

```
src/medsec/        pipeline: ingest, retrieval, drafting, groundedness, storage, api, cli
data/corpus/       synthetic policy corpus (frontmatter metadata)
data/golden/       60-question golden set incl. expected-abstain cases
evals/             harness + thresholds.yaml (CI regression gates)
web/               static review UI (no build step) — intake · review queue · dashboard
tests/             offline unit tests with a tiny fixture corpus
docs/              design spec, API contract, data spec, diagrams
```

## Deploy to Vercel

The repo deploys as-is from the GitHub link: [vercel.com/new](https://vercel.com/new) → import
`owlstormai/MedSec` → Deploy (no framework preset or env vars needed). `main.py` exposes the
FastAPI app for Vercel's zero-config Python runtime, and the offline drafter means no API keys
are required. Add `ANTHROPIC_API_KEY` in the project's environment settings to enable Claude
drafting.

One demo-tier caveat: on serverless, run history lives in SQLite under `/tmp`, which is
**per-instance** and resets on cold starts — so each instance auto-seeds itself with the
bundled sample run, and visitors always land on a populated dashboard. Reviews and uploads
persist only within a warm instance; for real persistence the production path (documented
above) is Marketplace Postgres.

## Author
**Paul Wojnicki** — [LinkedIn](https://linkedin.com/in/pauljwojnicki) · [Owlstorm LLC](https://www.owlstorm.ai)

## License
MIT © 2026 Paul Wojnicki, Owlstorm LLC — see [`LICENSE`](LICENSE).
