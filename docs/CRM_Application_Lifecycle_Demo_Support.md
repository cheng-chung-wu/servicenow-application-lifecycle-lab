# CRM Application Lifecycle Lab

## Demo Supporting Document

**Date:** 01 December 2026\
**Purpose:** Application Manager Interview Demonstration\
**Environment:** Local CRM API, ServiceNow PDI and simulated management workflows

> This document summarises a training simulation. It does not represent formal business acceptance, production approval or a production deployment.

---

## 1. UAT v2 — Test Execution Summary

**Application:** CRM API\
**Scope:** Customer Management, ERP Synchronisation and Data Persistence

| Test ID | Scenario                     | Evidence Status           |
| ------- | ---------------------------- | ------------------------- |
| UAT-V2-001 | Create Customer              | Historical PASS           |
| UAT-V2-002 | Retrieve Customer            | Historical PASS           |
| UAT-V2-003 | Update Customer              | Historical PASS           |
| UAT-V2-004 | Duplicate Email Validation   | Historical PASS           |
| UAT-V2-005 | ERP Customer Synchronisation | Prior Technical PASS      |
| UAT-V2-006 | Data Persistence             | Not individually verified |

**Supporting evidence:**

- Historical manual UAT: 6/6 passed on 15 November 2026 for the original UAT v1 test set. Those results do not establish a 6/6 PASS for UAT v2.
- Automated regression: 58 passed, 1 warning on 01 December 2026.
- ERP synchronisation: HTTP 200, unchanged customer UUID and no duplicate customer record.

**Verification Gap — UAT-DEF-001**

- Classification: Verification Gap, not a confirmed software defect
- Status: Open
- Severity: Low (provisional)
- Required action: Obtain individual data persistence UAT evidence for UAT-V2-006

No formal Business UAT Sign-off has been obtained.

---

## 2. Simulated Release Decision

**Application:** CRM API v2\
**Decision date:** 01 December 2026\
**Decision:** NO-GO — Postpone Release



**Rationale:**



The available automated regression and historical UAT results are positive. However, UAT-V2-006 remains individually unverified, UAT-DEF-001 is open, and formal Business UAT Sign-off is outstanding.



**Conditions to reconsider GO:**

1. Obtain individual UAT-V2-006 verification evidence.
2. Resolve or formally disposition UAT-DEF-001.
3. Obtain formal Business UAT Sign-off.
4. Reassess release readiness and document the decision.

This is a simulated management decision. No production release was approved or performed.

---

## 3. CRM API — Operational Runbook v1

**Live liveness check:** `GET /health` returns HTTP 200 with `{"status": "ok"}` when the handler responds. It does not verify SQLite database availability or overall business functionality.

**Simulated failure:** Postman Mock Server supplied the HTTP 200 and HTTP 503 responses for this exercise. The live liveness handler does not access storage. Actual CRM API requests that use storage can return HTTP 503 under temporary SQLite contention.



**Standard Incident Response:**

1. **Detect:** Identify an unsuccessful health check.
2. **Assess:** Evaluate the impact on CRM users and ERP synchronisation.
3. **Record:** Create or update the ServiceNow Incident with symptoms, impact, urgency and investigation notes.
4. **Escalate:** Involve the responsible technical support team when necessary.
5. **Validate:** Confirm that the live endpoint responds with HTTP 200. Separately verify SQLite-backed requests and affected business functions where applicable.
6. **Close:** Document the resolution, recovery evidence and follow-up actions.

**Reference Incident:** INC0010005 — Simulated CRM Health Check Failure.



Automated production monitoring has not been implemented.

---

## 4. Continuous Improvement Register

| ID      | Improvement Item                   | Priority | Status             |
| ------- | ---------------------------------- | -------- | ------------------ |
| CSI-001 | ERP–CRM Sync Error Prevention      | High     | Implemented in Lab |
| CSI-002 | Data Persistence UAT Evidence      | Medium   | Open               |
| CSI-003 | Health Check Monitoring & Alerting | Medium   | Proposed           |

**CSI-001:** Local corrective ERP synchronisation endpoint implemented and technically verified. Related to INC0010002, PRB0040001 and CHG0030001. No production deployment.



**CSI-002:** Obtain individual UAT evidence for SQLite data persistence and reassess release readiness.



**CSI-003:** Consider automated health-check monitoring and alerting as a future improvement.

---

## 5. Application Manager — Key Takeaways

This lab demonstrates how application management connects technical understanding with operational governance:

- Structured Incident, Problem and Change Management
- Evidence-based UAT and Release Readiness Assessment
- Risk-aware Go / No-Go recommendations
- Standardised operational procedures
- Continuous improvement and follow-up tracking

**Final scope statement:** Technical development and testing were performed in a local lab. ServiceNow workflows, UAT governance, release decisions and application operations include simulated scenarios. No production deployment or formal business approval is claimed.
