---
doc_id: access-control
title: Access Control Policy
doc_type: policy
control_family: access-control
effective_date: 2026-02-01
---

## 1. Purpose and Scope

This policy establishes how Meridian Health Software, Inc. grants, reviews, and revokes access to production systems, source code repositories, and customer data. It applies to all Meridian employees, contractors, and temporary workers ("staff") who require logical access to any Meridian system.

## 2. Role-Based Access Control

Meridian implements role-based access control (RBAC) across all production systems, internal tooling, and the customer data platform. Access is assigned to defined roles (for example, Support Engineer, Platform Engineer, Data Analyst) rather than to individuals directly, and individuals are mapped to the minimum set of roles necessary to perform their job function. Role definitions and their associated permissions are documented in the internal access catalog and are reviewed whenever a new system or data category is introduced.

## 3. Least Privilege

Access grants follow the principle of least privilege: staff are provisioned only the access required for their current job responsibilities, and elevated or administrative access is time-bound and requires a documented business justification approved by the requester's manager and the resource owner. Standing administrative access to production databases containing PHI is prohibited; engineers instead use just-in-time access requests that expire automatically after 8 hours.

## 4. Multi-Factor Authentication

Multi-factor authentication (MFA) using WebAuthn-compliant hardware security keys or platform authenticators is required for all staff accessing Meridian's identity provider, production infrastructure, source code repositories, and any system storing customer data. Password-only authentication is disabled for all corporate and production accounts. SMS-based one-time codes are not accepted as a primary MFA factor due to SIM-swap risk; WebAuthn or a TOTP authenticator app are the only supported second factors, with WebAuthn required for all administrative and production access.

## 5. Access Reviews

Access to production systems and customer data is reviewed on a quarterly basis. Each quarter, resource owners certify that every staff member with access to their system still requires that access at their current permission level; any access that is no longer needed is revoked within 5 business days of the review. Access review completion is tracked centrally and reported to the Security Officer. Ad hoc reviews are additionally triggered by role changes, transfers between teams, or security incidents.

## 6. Onboarding and Offboarding

New staff are provisioned access only after completing background screening (per the Human Resources Security Policy) and signing a confidentiality agreement. Access provisioning is scoped to the employee's role from day one using RBAC role templates.

When employment or a contractor engagement ends, whether voluntary or involuntary, all logical access (identity provider, VPN, source control, production systems, and SaaS tools) is revoked within 24 hours of the termination being recorded in the HR system. Involuntary terminations trigger immediate access revocation at the time of notification, ahead of the standard 24-hour window, coordinated between HR and the Platform Security on-call engineer.

## 7. Privileged Account Management

Privileged (administrative) accounts are separate from standard user accounts; staff who require administrative access use a distinct, MFA-protected privileged account rather than elevating their standard account. All privileged account activity is logged to the centralized logging platform described in the Logging and Monitoring Policy and is retained for one year.

## 8. Session Management

Interactive sessions to the corporate identity provider and administrative consoles time out after 15 minutes of inactivity, requiring re-authentication. Application sessions for the customer-facing product time out after 30 minutes of inactivity.

## 9. Third-Party and Vendor Access

Any access granted to a third party or subprocessor is governed jointly by this policy and the Third-Party and Vendor Risk Management Policy, and requires a signed agreement prior to provisioning.

## 10. Roles and Responsibilities

The Security Officer owns this policy. Resource owners are responsible for conducting quarterly access certifications for the systems they own. The People Operations team is responsible for notifying Platform Security of all terminations within one hour of processing, to support the 24-hour offboarding requirement.
