---
doc_id: vendor-management
title: Third-Party and Vendor Risk Management Policy
doc_type: policy
control_family: vendor-management
effective_date: 2025-10-01
---

## 1. Purpose and Scope

This policy defines how Meridian Health Software, Inc. evaluates, onboards, monitors, and offboards third-party vendors and subprocessors, including any subprocessor that stores, processes, or transmits customer data or protected health information (PHI) on Meridian's behalf.

## 2. Vendor Risk Tiering

Every vendor is assigned a risk tier at onboarding based on the sensitivity of data accessed and the criticality of the service provided:

- **Tier 1 (Critical):** Subprocessors that store or process customer PHI, or that are essential to production availability (e.g., cloud infrastructure, database hosting).
- **Tier 2 (High):** Vendors with access to non-PHI customer data or internal systems, without which a significant business function would be impaired.
- **Tier 3 (Moderate):** Vendors with limited access to internal, non-customer data.
- **Tier 4 (Low):** Vendors with no access to Meridian or customer data (e.g., office supplies, facilities).

Tiering determines the depth of due diligence performed and the frequency of reassessment.

## 3. Onboarding Due Diligence

Before a Tier 1 or Tier 2 vendor is onboarded, Meridian's Vendor Management function collects and reviews security documentation appropriate to the tier, which may include a completed security questionnaire, evidence of the vendor's own security program, and references from existing customers. Onboarding of a Tier 1 vendor requires sign-off from the Security Officer.

## 4. Business Associate Agreements

Any subprocessor that will create, receive, maintain, or transmit PHI on Meridian's behalf is required to execute a Business Associate Agreement (BAA) with Meridian before any PHI is shared, in accordance with the HIPAA Compliance Program Overview. No PHI is transmitted to a subprocessor absent an executed BAA on file. Meridian's Vendor Management function maintains a current inventory of all subprocessors with signed BAAs, which is made available to customers upon request as part of Meridian's subprocessor list.

## 5. Ongoing Monitoring and Reassessment

Tier 1 vendors are reassessed at least annually, including a refreshed review of their security posture and confirmation that their BAA remains current and accurate. Tier 2 vendors are reassessed at least every two years. Reassessment includes verifying the vendor has not experienced a security incident affecting Meridian data and that their subprocessor list (if any) has not materially changed without notice to Meridian.

## 6. Vendor Incident Notification

Vendor contracts for Tier 1 and Tier 2 vendors require the vendor to notify Meridian of any security incident that may affect Meridian or customer data without undue delay, and in any case within timeframes specified in the vendor contract. Vendor-reported incidents are handled by Meridian's Incident Response Team under the Incident Response Plan.

## 7. New Subprocessor Notice

When Meridian intends to engage a new subprocessor that will access customer PHI, affected customers are given advance notice through the customer notification channel defined in their agreement, consistent with contractual subprocessor change notice periods, before the new subprocessor is granted access.

## 8. Vendor Offboarding

When a vendor relationship ends, Vendor Management confirms that all Meridian and customer data held by the vendor is returned or securely destroyed, that any BAA obligations regarding post-termination data handling are honored, and that any system access or integration credentials issued to the vendor are revoked.

## 9. Exceptions

Any exception to vendor onboarding or reassessment requirements must be approved in writing by the Security Officer and documented with a compensating control and review date.

## 10. Roles and Responsibilities

The Vendor Management function owns day-to-day execution of onboarding, reassessment, and offboarding. The Security Officer approves onboarding of Tier 1 vendors and owns this policy, reviewing it at least annually. Legal is responsible for negotiating and maintaining BAAs and vendor contract security terms.
