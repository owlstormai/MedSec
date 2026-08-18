---
doc_id: tiny-enc
title: Tiny Encryption Policy
doc_type: policy
control_family: cryptography
effective_date: 2026-01-01
---
## 1. Encryption at Rest
All customer data is encrypted at rest using AES-256 with keys managed in AWS KMS.
Encryption keys are rotated annually and stored in HSM-backed key vaults.

## 2. Encryption in Transit
All data in transit is protected with TLS 1.2 or higher across public networks.
