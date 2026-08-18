---
doc_id: incident-response
title: Incident Response Plan
doc_type: procedure
control_family: incident-response
effective_date: 2025-11-01
---

## 1. Purpose and Scope

This plan describes how Meridian Health Software, Inc. detects, triages, responds to, and communicates about security incidents affecting its production environment, customer data, or corporate systems. It applies to all confirmed and suspected security incidents, including those affecting electronic protected health information (ePHI).

## 2. Incident Response Team and On-Call Coverage

Meridian maintains 24/7 on-call coverage for security and platform incidents. A primary and secondary on-call engineer are staffed at all times, using a follow-the-sun rotation managed through the on-call paging system. Any staff member, customer, or automated monitoring alert can trigger the on-call rotation. The on-call engineer is required to acknowledge a page within 15 minutes.

The Incident Response Team (IRT) is composed of the on-call engineer, the Incident Commander (a rotating role staffed by senior engineering leadership), the Security Officer, and, for incidents involving customer data, a member of the Customer Success team. The Security Officer has authority to declare a security incident and activate the full IRT at any time.

## 3. Severity Tiers

Incidents are classified into four severity tiers at declaration and re-evaluated as new information emerges:

- **SEV-1 (Critical):** Confirmed unauthorized access to, or exposure of, customer PHI, or a complete production outage. Requires immediate IRT activation and executive notification.
- **SEV-2 (High):** Significant service degradation, or a security control failure with a plausible path to data exposure, without confirmed exposure.
- **SEV-3 (Medium):** Isolated security issue with limited blast radius and no evidence of data exposure (e.g., a single compromised non-privileged account, contained quickly).
- **SEV-4 (Low):** Suspicious activity or a policy violation that does not indicate compromise, tracked for trend analysis.

## 4. Detection and Triage

Incidents are detected through the centralized monitoring and alerting platform described in the Logging and Monitoring Policy, employee reports, customer reports, or third-party notifications (including findings from the annual penetration test). Upon detection, the on-call engineer triages the event within 30 minutes to assign an initial severity tier and determine whether IRT activation is required.

## 5. Containment, Eradication, and Recovery

Once an incident is confirmed, the IRT follows a standard containment-eradication-recovery workflow: isolate affected systems or accounts, preserve forensic evidence (logs, memory captures, and disk snapshots where feasible), eliminate the root cause, and restore affected services from known-good state, coordinating with the Business Continuity and Disaster Recovery Policy when a failover or restore-from-backup is required.

## 6. Customer Notification

For any confirmed SEV-1 incident involving unauthorized access to, or acquisition of, a customer's PHI, Meridian notifies the affected customer within 72 hours of the incident being confirmed by the IRT. Notification is delivered to the customer's designated security contact and includes the nature of the incident, categories of data involved, and containment status known at the time of notification, with follow-up updates provided at least every 24 hours until resolution. This 72-hour customer notification commitment is a contractual obligation independent of, and typically faster than, regulatory breach notification timelines described in the HIPAA Compliance Program Overview.

## 7. Post-Incident Review

Every SEV-1 and SEV-2 incident is followed by a blameless post-incident review conducted within 10 business days of resolution. The review documents the timeline, root cause, and corrective actions, and is tracked to completion by the Security Officer.

## 8. Tabletop Exercises

Meridian conducts an incident response tabletop exercise at least annually, involving the full Incident Response Team and simulating a realistic scenario (such as a ransomware event or a compromised third-party subprocessor). Findings from each tabletop exercise are documented and used to update this plan; the most recent tabletop exercise was conducted in the third quarter of 2025.

## 9. Communication and Escalation

Internal incident communication occurs in a dedicated, access-restricted channel created at IRT activation. External communications, including any customer or regulatory notification, must be approved by the Security Officer or their delegate before being sent, to ensure accuracy and legal review.

## 10. Roles and Responsibilities

The Security Officer owns this plan and has final authority to declare and close incidents. The on-call engineer is responsible for initial triage and containment. Customer Success is responsible for executing customer notifications once approved.
