---
doc_id: business-continuity
title: Business Continuity and Disaster Recovery Policy
doc_type: policy
control_family: business-continuity
effective_date: 2025-09-15
---

## 1. Purpose and Scope

This policy defines Meridian Health Software, Inc.'s approach to maintaining service availability and recovering production systems and customer data following a disruptive event, including infrastructure failure, regional cloud outage, or a destructive security incident. It applies to all production systems that support the customer-facing platform.

## 2. Recovery Objectives

Meridian's documented recovery objectives for the production platform are:

- **Recovery Point Objective (RPO): 1 hour.** In a disaster scenario, Meridian targets no more than 1 hour of data loss, measured from the most recent successful backup or replication checkpoint.
- **Recovery Time Objective (RTO): 4 hours.** Meridian targets restoring the production platform to a functional state within 4 hours of a declared disaster.

These objectives are validated through the annual disaster recovery test described in Section 5 and are reviewed whenever the production architecture changes materially.

## 3. Backup Strategy

Full backups of all production databases are taken daily, and are encrypted at rest using AES-256 in accordance with the Encryption and Key Management Policy. Backups are retained for 35 days on a rolling basis, with monthly backups retained for 1 year for audit purposes. Backup integrity is verified automatically after each backup job, and a sample restore is performed monthly to confirm backups are usable, not merely present.

## 4. Cross-Region Replication

Production data is replicated across AWS regions in near-real time: the primary region is us-east-1, with continuous cross-region replication to a standby region, us-west-2. In the event the primary region becomes unavailable, Meridian can fail over customer-facing services to the standby region. Replication lag is monitored continuously, and an alert fires if replication lag exceeds 15 minutes, supporting the 1-hour RPO target.

## 5. Disaster Recovery Testing

Meridian performs a full disaster recovery test at least annually, exercising an actual failover of production traffic to the standby region (us-west-2) and validating that the platform is restored within the 4-hour RTO and with data loss within the 1-hour RPO. The most recent full DR test was completed in the second quarter of 2026 and is documented in an internal test report retained by the Security Officer. Findings and remediation items from each DR test are tracked to closure before the next annual cycle.

## 6. Business Continuity Planning

In addition to technical disaster recovery, Meridian maintains a business continuity plan covering the availability of key personnel, communication channels, and critical vendors (per the Third-Party and Vendor Risk Management Policy) needed to operate during a prolonged disruption. This plan identifies backup points of contact for every role on the Incident Response Team so that a single unavailable individual does not block recovery.

## 7. Failover and Escalation

Failover to the standby region can be initiated by the on-call Platform Engineer with approval from the Incident Commander, following the procedures defined in the Incident Response Plan. Failover decisions and timing are logged for the post-incident review.

## 8. Communication During an Outage

During a declared disaster or extended outage, Meridian publishes status updates to its customer-facing status page at least every 30 minutes until service is restored, and directly notifies enterprise customers' designated contacts consistent with the notification approach in the Incident Response Plan.

## 9. Dependencies on Cloud Provider

Meridian's production environment runs entirely on AWS-managed infrastructure. Business continuity planning accounts for AWS regional outages as the primary disaster scenario; Meridian does not operate its own physical data centers.

## 10. Review and Ownership

This policy is reviewed at least annually by the Security Officer, and after any DR test that identifies a gap between actual and target recovery times. The Platform Engineering team owns execution of backups, replication, and DR testing; the Security Officer owns the policy and reports DR test results to executive leadership.
