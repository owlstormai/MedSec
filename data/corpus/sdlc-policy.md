---
doc_id: sdlc-policy
title: Secure Software Development Lifecycle Policy
doc_type: policy
control_family: sdlc
effective_date: 2026-03-01
---

## 1. Purpose and Scope

This policy defines the security controls Meridian Health Software, Inc. applies throughout the software development lifecycle, from code authoring through production deployment. It applies to all services and applications that make up the Meridian production platform.

## 2. Source Control and Branch Protection

All application source code is maintained in version-controlled repositories with branch protection enabled on the main branch. Direct pushes to the main branch are disabled for all repositories that build production services; changes must be introduced through a pull request.

## 3. Code Review

Every pull request targeting the main branch requires at least one approval from a peer engineer who did not author the change before it can be merged. Pull requests touching authentication, authorization, or cryptographic code additionally require approval from a member of the Platform Security team. Code review is enforced by repository configuration, not solely by process; merges are technically blocked without the required approval.

## 4. Static Application Security Testing (SAST)

Every pull request is automatically scanned by a static application security testing (SAST) tool as part of the continuous integration (CI) pipeline. Findings classified as critical or high severity block the pull request from merging until resolved or formally risk-accepted by a member of the Platform Security team.

## 5. Dependency and Software Composition Scanning

The CI pipeline includes automated dependency scanning (software composition analysis) on every build to identify open-source components with known vulnerabilities. Dependencies with a critical-severity known vulnerability block the build; high-severity findings must be remediated or risk-accepted within 30 days. Dependency scans also run on a scheduled daily basis against the main branch to catch newly disclosed vulnerabilities in already-merged code.

## 6. Staging Environment

Meridian maintains a staging environment that mirrors the production architecture, using de-identified synthetic data rather than real customer data. All changes are deployed to staging and undergo automated test execution and, for significant changes, manual QA verification before being promoted to production.

## 7. Change Management and Change Advisory

Deployments to the production environment require review and approval through a Change Advisory process. Standard, low-risk changes (such as routine dependency updates that pass all automated checks) follow a lightweight approval by the deploying engineer's team lead. Changes affecting authentication, encryption, data handling, or infrastructure require review by the Change Advisory Board (CAB), which includes representation from Platform Security and Platform Engineering, before deployment to production. Emergency changes may bypass standard CAB timing but require retroactive CAB review within 2 business days.

## 8. Build and Release Integrity

Production build artifacts are signed and their provenance is tracked from commit to deployment. Only artifacts built by the CI pipeline from reviewed, merged code are eligible for production deployment; manual, unreviewed deployment of artifacts to production is prohibited.

## 9. Secrets Management

Application secrets (API keys, database credentials, service tokens) are never stored in source code. Secrets are managed through a dedicated secrets management service and injected into services at runtime. Automated scanning of repositories for accidentally committed secrets runs on every push, and any detected secret triggers immediate rotation.

## 10. Security Testing Prior to Release

In addition to SAST and dependency scanning, significant new features that handle customer data or authentication undergo a security-focused design and code review by Platform Security before release, independent of the broader third-party penetration testing program described in the Penetration Testing Attestation Letter.

## 11. Roles and Responsibilities

Engineering leads are responsible for ensuring their teams follow branch protection, code review, and CI scanning requirements. The Change Advisory Board is responsible for reviewing and approving higher-risk production changes. The Security Officer owns this policy and reviews it at least annually, or after any significant change to the deployment architecture.
