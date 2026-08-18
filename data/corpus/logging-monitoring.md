---
doc_id: logging-monitoring
title: Logging and Monitoring Policy
doc_type: policy
control_family: logging-monitoring
effective_date: 2025-08-15
---

## 1. Purpose and Scope

This policy defines how Meridian Health Software, Inc. collects, protects, and monitors log data across its production environment to support security detection, incident investigation, and operational reliability.

## 2. Centralized Log Collection

Logs from all production sources, including application servers, databases, authentication systems, cloud infrastructure (API activity, network flow logs), and administrative consoles, are forwarded to a centralized logging platform. Logging is enabled by default for all new production services as part of the standard service template; disabling logging on a production service requires a documented exception approved by the Security Officer.

## 3. Log Content

Collected logs include, at minimum, authentication events (successful and failed logins, MFA challenges), authorization changes, administrative actions, key management operations (as described in the Encryption and Key Management Policy), and application errors. Logs record the acting principal, timestamp, source, and action taken, without recording sensitive field values such as full PHI content or credentials in plaintext.

## 4. Retention

Centralized log data is retained for 1 year (365 days) from the date of collection. Logs relevant to an open security investigation are retained beyond the standard retention period until the investigation and any associated post-incident review are closed.

## 5. Tamper-Evidence and Integrity

The centralized logging platform is configured to be tamper-evident: logs are written to write-once storage, and administrative users, including members of the Platform Security team, do not have the ability to modify or delete individual log entries after they are written. Any attempt to alter log retention configuration is itself logged and generates an alert.

## 6. Monitoring and Alerting

Meridian operates continuous, automated monitoring of production systems and the centralized log platform, with detection rules covering authentication anomalies, privilege escalation, unusual data access patterns, and infrastructure misconfiguration. Alerts are routed to the on-call rotation described in the Incident Response Plan.

## 7. Alerting Service Level Objectives

Meridian maintains the following alerting service level objectives (SLOs):

- Critical (P1) alerts, indicating a likely active security incident or full production outage, are acknowledged by the on-call engineer within 15 minutes of being triggered.
- High (P2) alerts are acknowledged within 30 minutes.
- Medium (P3) alerts are acknowledged within 4 business hours.

Alert acknowledgment times are tracked and reviewed monthly to identify gaps in coverage or tuning needs.

## 8. Log Review

In addition to automated alerting, Platform Security performs a manual review of high-value log sources (administrative actions and key management operations) on a weekly basis to identify patterns that automated rules may not catch.

## 9. Access to Logs

Access to the centralized logging platform is restricted to members of Platform Security and Platform Engineering who require it for their role, is provisioned under the Access Control Policy, and requires multi-factor authentication.

## 10. Use in Incident Response

Log data is a primary source of evidence during incident triage, containment, and post-incident review under the Incident Response Plan. Logs are also used to support the annual access reviews described in the Access Control Policy by providing evidence of actual system usage.

## 11. Roles and Responsibilities

The Platform Security team owns the configuration and monitoring of the centralized logging platform and is responsible for tuning detection rules and meeting alerting SLOs. The Security Officer owns this policy and reviews it at least annually, including verification that log retention and tamper-evidence configuration remain intact.
