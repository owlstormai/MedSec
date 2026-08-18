---
doc_id: data-governance
title: Data Governance and Retention Policy
doc_type: policy
control_family: data-governance
effective_date: 2026-01-01
---

## 1. Purpose and Scope

This policy defines how Meridian Health Software, Inc. classifies, handles, retains, and deletes data across its platform, including customer data and protected health information (PHI) processed on behalf of Meridian's covered-entity and business-associate customers.

## 2. Data Classification

All data handled by Meridian is classified into one of four tiers:

- **Public:** Information approved for public release (e.g., marketing materials).
- **Internal:** Non-sensitive internal business information.
- **Confidential:** Sensitive business information, including customer account metadata that is not PHI.
- **Restricted-PHI:** Protected health information and any data that could reasonably be combined to identify a patient and their health information.

Classification determines the handling requirements applied to a given dataset, including which encryption controls from the Encryption and Key Management Policy apply and which staff roles may access it under the Access Control Policy.

## 3. PHI Handling Requirements

Restricted-PHI data is subject to the strictest handling requirements: it may only be accessed by staff whose role requires it, must be encrypted at rest and in transit at all times, may not be exported to unmanaged devices or personal accounts, and may not be used in non-production or test environments in identifiable form. Non-production and staging environments use de-identified or synthetic data, as described in the Secure Software Development Lifecycle Policy.

## 4. Data Minimization

Meridian collects and retains only the data elements necessary to provide the contracted service to each customer. Product and engineering teams are required to document the purpose of any new data element collected from or on behalf of a customer as part of the design review process.

## 5. Retention Periods

Customer PHI processed through the Meridian platform is retained for 7 years from the date of creation, consistent with common healthcare record retention requirements, unless a shorter or longer period is specified in the customer's agreement with Meridian. Non-PHI operational data (such as system logs) follows the retention periods defined in the Logging and Monitoring Policy rather than this 7-year standard. Backup copies of PHI follow the same 7-year retention ceiling as primary data, subject to the backup retention schedule in the Business Continuity and Disaster Recovery Policy.

## 6. Data Subject and Customer Deletion Requests

When Meridian receives a verified request to delete specific customer data, whether from the customer directly or relayed by the customer on behalf of a patient exercising their rights, Meridian completes deletion of the identified data from production systems within 30 days of verifying the request. Deletion from backup media occurs on the normal backup expiration cycle, and Meridian documents this backup deletion timeline to the requesting customer at the time the deletion request is fulfilled. Deletion requests and their completion dates are logged for audit purposes.

## 7. Secure Disposal

When storage media or hardware reaches end of life, data is destroyed using cryptographic erasure (destruction of the encryption key rendering the AES-256-encrypted data unrecoverable) or NIST 800-88 compliant physical destruction, consistent with the media's classification.

## 8. Data Ownership

Customer data, including PHI, remains the property of the customer at all times. Meridian acts as a processor and, for PHI, a business associate, and does not use customer data for any purpose outside providing and improving the contracted service, as further described in customer agreements and the HIPAA Compliance Program Overview.

## 9. Data Portability

Upon request, and subject to the terms of the customer agreement, Meridian provides customers with an export of their data in a structured, commonly used format to support portability at contract termination.

## 10. Roles and Responsibilities

The Security Officer, in coordination with the Privacy function, owns this policy and the data classification scheme. Engineering teams are responsible for implementing classification-appropriate handling controls in the systems they build. Customer Success coordinates the intake and verification of deletion requests received from customers.
