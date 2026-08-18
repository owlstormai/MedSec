---
doc_id: enc-policy
title: Encryption and Key Management Policy
doc_type: policy
control_family: cryptography
effective_date: 2026-01-15
---

## 1. Purpose and Scope

This policy defines how Meridian Health Software, Inc. ("Meridian") protects electronic protected health information (ePHI) and other sensitive data through encryption, both while it is stored ("at rest") and while it moves across networks ("in transit"). It applies to all production systems, databases, object storage, backups, and any Meridian-managed endpoint that processes customer data, including data belonging to Meridian's covered-entity and business-associate customers.

## 2. Encryption at Rest

All customer data stored by Meridian, including primary databases, object storage buckets, and backup archives, is encrypted at rest using AES-256. Database volumes use full-disk encryption; object storage uses server-side encryption with AES-256; and application-layer fields classified as Restricted-PHI receive an additional layer of field-level AES-256 encryption before being written to disk. No production data store is permitted to operate in an unencrypted state, and this control is verified as part of the quarterly internal control assessment.

## 3. Encryption in Transit

All data in transit between Meridian services, and between Meridian and its customers, is encrypted using TLS 1.2 or higher. TLS 1.0 and TLS 1.1 are disabled on all public-facing endpoints and load balancers. TLS 1.3 is enabled and preferred where client compatibility allows. Internal service-to-service traffic within the production Virtual Private Cloud (VPC) is also encrypted in transit using mutual TLS. Weak cipher suites (including any suite using RC4, 3DES, or export-grade ciphers) are disabled on all load balancers and API gateways.

## 4. Key Management

Encryption keys are managed exclusively through AWS Key Management Service (AWS KMS). Customer master keys (CMKs) used to protect production data are backed by FIPS 140-2 validated hardware security modules (HSMs); Meridian does not permit software-only key storage for any key that protects customer data. Key material never leaves the HSM boundary in plaintext form.

Cryptographic keys used to protect customer data are rotated on an annual basis (every 365 days) at minimum. Key rotation is performed automatically by AWS KMS for CMKs, and rotation events are logged to the centralized audit log described in the Logging and Monitoring Policy. In addition to scheduled annual rotation, keys are rotated on demand in the event of suspected key compromise, in coordination with the Incident Response Plan.

## 5. Key Access and Separation of Duties

Access to KMS key administration functions is restricted to a small group of members of the Platform Security team and requires multi-factor authentication, consistent with the Access Control Policy. No single engineer holds both key administration and application deployment permissions for production key material; these duties are separated to reduce the risk of unilateral key misuse. All key usage (encrypt, decrypt, and re-encrypt operations) is logged and retained per the Logging and Monitoring Policy.

## 6. Algorithm and Configuration Standards

Meridian's approved cryptographic algorithm is AES-256 in GCM mode for symmetric encryption of data at rest. RSA-2048 or higher is used where asymmetric encryption is required (for example, for signing software artifacts in the build pipeline described in the Secure Software Development Lifecycle Policy). Hashing of stored credentials uses a memory-hard algorithm (Argon2id) rather than reversible encryption.

## 7. Backup Encryption

Daily backups described in the Business Continuity and Disaster Recovery Policy are encrypted using the same AES-256 standard applied to primary data stores, using distinct KMS keys scoped to the backup vault. Backup encryption keys follow the same annual rotation cadence as production keys.

## 8. Exceptions and Review

Any exception to this policy must be documented, risk-assessed, and approved in writing by the Security Officer, with a defined expiration date not to exceed 12 months. This policy is reviewed at least annually by the Security Officer and updated as needed to reflect changes in the threat landscape, regulatory requirements, or Meridian's technical architecture.

## 9. Roles and Responsibilities

The Security Officer owns this policy and approves exceptions. The Platform Security team implements and monitors encryption and key management controls in production. Engineering leads are responsible for ensuring new services adopt approved encryption libraries and KMS-backed key management before handling customer data.
