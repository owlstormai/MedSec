# Data authoring spec

Fictional vendor: **Meridian Health Software, Inc.** — a HIPAA-covered SaaS EHR-adjacent vendor.
Everything synthetic, no real company or copied policy text.

## data/corpus/*.md  (11 policy documents)
Each file starts with YAML frontmatter:
```yaml
---
doc_id: enc-policy            # kebab-case, stable, used in citations & golden set
title: Encryption and Key Management Policy
doc_type: policy              # policy | procedure | attestation | architecture
control_family: cryptography  # one of: access-control, cryptography, incident-response,
                              # business-continuity, hr-security, sdlc, vendor-management,
                              # logging-monitoring, data-governance, physical, compliance
effective_date: 2026-01-15
---
```
Body: 500–900 words of markdown, section headings (## numbered), concrete testable facts.
Required docs & key facts (facts MUST be stated explicitly so retrieval can find them):
1. enc-policy — AES-256 at rest, TLS 1.2+ in transit, AWS KMS, annual key rotation, HSM-backed.
2. access-control — RBAC, least privilege, MFA (WebAuthn) for all staff, quarterly access reviews, 24h offboarding.
3. incident-response — 24/7 on-call, severity tiers, customer notification within 72 hours, annual tabletop.
4. business-continuity — RPO 1h / RTO 4h, daily encrypted backups, cross-region replication, annual DR test.
5. hr-security — background checks, annual security & HIPAA training, sanctions policy.
6. sdlc-policy — code review required, SAST/dependency scanning in CI, staging env, change advisory for prod.
7. vendor-management — vendor risk tiers, annual reassessment, BAAs required for PHI subprocessors.
8. logging-monitoring — centralized logs, 1-year retention, tamper-evident, alerting SLOs.
9. data-governance — data classification, PHI handling, retention 7 years, deletion within 30 days of request.
10. hipaa-compliance — designated Security Officer, risk analysis per §164.308(a)(1), BAA program, breach notification process.
11. pentest-attestation — annual third-party penetration test (attestation letter style), quarterly vuln scans, remediation SLAs (critical 15 days).

**Deliberate gaps** (do NOT cover anywhere — these power abstention tests): SOC 1 report,
on-premises deployment, EU data residency, quantum-resistant cryptography, cyber insurance
coverage amounts, FedRAMP, bug bounty program, ISO 27001 certification status.

## data/golden/golden_set.yaml
```yaml
questions:
  - id: G-001
    question: "Is customer data encrypted at rest, and with what algorithm?"
    expected_route: auto_answered        # auto_answered | needs_review | abstained
    expected_doc_ids: [enc-policy]       # docs a good retriever must surface
    reference_answer: "Yes; AES-256 at rest with AWS KMS-managed, HSM-backed keys rotated annually."
    notes: "direct single-doc fact"
```
60 questions total: ~34 auto (direct facts), ~14 review (multi-doc synthesis, partial coverage,
or ambiguous phrasing), ~12 abstain (the deliberate gaps above). expected_doc_ids: [] for abstain.
Mix phrasing styles: HECVAT-ish, CAIQ-ish, HIPAA citation style ("per §164.312(a)(2)(iv)...").

## scripts/make_questionnaire.py
Generates data/questionnaires/sample_hecvat.xlsx via openpyxl:
- Sheet "Questionnaire", header row: Section | Qnum | Question | Vendor Answer | Comments
- 40 rows drawn from golden set questions (keep golden ids in Qnum, e.g. "G-001"),
  spanning all three expected routes; bold header, frozen top row, sensible column widths.
- Deterministic (no randomness). Run from repo root: `.venv/bin/python scripts/make_questionnaire.py`
