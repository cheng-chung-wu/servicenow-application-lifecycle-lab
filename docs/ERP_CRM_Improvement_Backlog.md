# ERP–CRM Technical Improvement Backlog

**Project:** ServiceNow Application Lifecycle Lab
**Document version:** 1.0
**Date:** 17 November 2026

This backlog records preventive and technical improvements following the resolution
of Incident **INC0010002**. Incident resolution does not imply that these
improvements have been implemented or that production readiness has been established.

## Context and evidence baseline

- Related incident: **INC0010002 — Resolved** (user-supplied status).
- Delivered feature: `PATCH /erp/customers/{external_id}`.
- Feature commit: `c401678` (user-supplied reference).
- Baseline regression result: **32 passed, 1 warning**.
- Current lab storage: process-local, in-memory customer dictionary.
- No live ERP connector has been tested. Local API requests simulate ERP updates;
  they do not constitute real ERP integration evidence.

These baseline references provide context, not evidence that any backlog item is
complete. No tests were executed as part of restoring this document.

## IMP-001 — Enforce ERP External ID Uniqueness

| Attribute | Value |
| --- | --- |
| Priority | High |
| Type | Data Integrity / Preventive Improvement |
| Status | Completed |
| Related Incident | INC0010002 |

### Problem

Before IMP-001, customer creation and updates accepted duplicate non-null ERP
external IDs. The ERP update endpoint rejected ambiguous matches but did not
prevent those duplicates from entering the customer store.

### Business Impact

Ambiguous customer matching can interrupt synchronisation and require manual data
correction. It also reduces confidence that CRM records represent the correct ERP
customer.

### Proposed Solution

Implemented non-null external-ID uniqueness in `POST /customers` and
`PATCH /customers/{customer_id}`. Both return HTTP 409 for an external ID already
owned by another customer, before changing stored data. Matching remains exact
and case-sensitive. Multiple null external IDs are allowed, and a customer may
retain its own external ID. Existing case-insensitive email uniqueness validation
is unchanged. When persistent storage is introduced under IMP-002, preserve these
rules and add a database uniqueness constraint.

### Acceptance Criteria

- [x] Non-null external IDs are unique across customer records.
- [x] Creating a customer with an existing non-null external ID returns HTTP 409.
- [x] Updating a customer to another customer's external ID returns HTTP 409.
- [x] Retaining the same external ID on its current customer is permitted.
- [x] Multiple customers with a null external ID remain permitted.
- [x] Rejected operations preserve all existing customer data and timestamps and create no records.
- [x] Matching rules are documented and automated tests cover creation, updates and rejected operations.

### Dependencies

- Agreement on and documentation of identifier matching rules.
- Identification and resolution of any existing duplicate identifiers.
- Coordination with IMP-002 so database constraints preserve the same behaviour.

### Evidence

- TDD RED–GREEN completed for duplicate creation and duplicate update: both tests
  first failed because duplicates were accepted, then passed with HTTP 409 after
  enforcement was implemented.
- Boundary tests passed for multiple null external IDs, retaining a customer's own
  external ID and case-sensitive matching.
- UAT-IMP001-01 passed: duplicate creation returned HTTP 409; only the original
  customer remained, with its complete record unchanged.
- UAT-IMP001-02 passed: duplicate update returned HTTP 409; both records, UUIDs,
  fields and timestamps remained unchanged. No partial update occurred.
- The duplicate-update regression test also verifies complete-record preservation
  when a conflicting external ID is submitted alongside a valid name change.
- Post-merge regression: **37 passed, 1 existing warning** (user-supplied result).
  The existing TestClient/httpx `StarletteDeprecationWarning` is non-blocking.
- Detailed TDD, boundary and UAT evidence is recorded in Step 24 of
  `docs/CRM_Exercise_Log_2026-11-16.md`.

Release details (user-supplied evidence):

| Item | Detail |
| --- | --- |
| Branch | `main` |
| Commit | `b5b5b6a` |
| Merge method | Fast-forward |
| Release scope | Local main branch only |
| Remote deployment | Not verified |

Completion applies to the local lab implementation and verification only. No
remote deployment has been verified, and no production deployment is claimed.
This documentation update did not rerun tests or independently verify the merge.

## IMP-002 — Implement Persistent Customer Storage

| Attribute | Value |
| --- | --- |
| Priority | High |
| Type | Data Persistence / Reliability |
| Status | SQLite implemented in the lab. Manual UAT and operational recovery remain open. |
| Related Incident | INC0010002 |

### Historical Baseline

Before SQLite, customer records existed only in memory. Application restarts or
development reloads discarded the data, and separate server processes did not
share the same dictionary. The reported regression result at that baseline was
32 passed with 1 warning.

### Business Impact

Loss of customer records disrupts repeatable demonstrations and breaks continuity
between ERP identifiers and CRM customers. Recreating records can produce new UUIDs
and complicate incident investigation and recovery verification.

### Original Proposed Solution

Introduce **SQLite** as the initial database, using a persistent database file for
the local lab. Keep storage access simple and preserve the existing API contracts.
Store UUIDs, external IDs and UTC timestamps without regenerating them on reads or
restarts. Define schema initialisation, transaction handling and a controlled
approach for importing any required in-memory records. Use an isolated temporary
database for automated tests.

### Original Acceptance Criteria

See the current IMP-002 requirements linked below for the verified technical checklist.

- [ ] Customer records survive an application shutdown and restart using the same database file.
- [ ] Customer UUIDs and ERP external IDs remain unchanged after restart.
- [ ] Stored business fields and timestamps remain unchanged by restart or retrieval.
- [ ] Existing health, creation, listing, retrieval, UUID update and ERP update functionality continues working.
- [ ] Existing validation, HTTP error responses and email uniqueness behaviour are preserved.
- [ ] Any external-ID constraints delivered under IMP-001 are preserved.
- [ ] Failed writes do not leave partially updated records.
- [ ] Automated tests use isolated storage and the full regression suite passes.
- [ ] Database setup, file location and restart verification are documented.

### Original Dependencies

- Selection of a minimal SQLite access approach and database file location.
- Schema and transaction design, coordinated with IMP-001.
- A decision on whether any existing lab data requires import.

### Current Implementation and Evidence

SQLite persistence has since been implemented in the local lab. Automated tests
cover persistence across application instances and recovery experiments with
temporary databases. See the
[IMP-002 SQLite persistence requirements and evidence](IMP-002_SQLite_Persistence_Requirements.md)
for the implementation baseline and verified results.

Manual persistence UAT (`UAT-V2-006`) and operational backup and restore
procedures and rehearsal remain outstanding. Production readiness remains
unverified.

## IMP-003 — Avoid Unnecessary Timestamp Updates

| Attribute | Value |
| --- | --- |
| Priority | Medium |
| Type | Data Consistency / Integration Efficiency |
| Status | Open |
| Related Incident | INC0010002 |

### Problem

Successful PATCH requests currently advance `updated_at` even when submitted
business values already match the stored record. Repeated synchronisation can
therefore appear to create new changes when no business data has changed.

### Business Impact

Misleading modification times can complicate audit interpretation and trigger
unnecessary downstream processing or synchronisation work.

### Proposed Solution

Compare validated supplied values with the stored customer before writing. For a
valid request with no effective business change, return the existing customer with
HTTP 200 and preserve `updated_at`. Set a new UTC timestamp only when business data
changes. Apply and document this rule consistently for both UUID-based and
external-ID-based PATCH operations, preserving existing validation and conflicts.

### Acceptance Criteria

- [ ] Identical repeated PATCH requests return HTTP 200 without changing `updated_at`.
- [ ] No-change responses preserve all customer fields, including UUID and `created_at`.
- [ ] Actual business changes update the requested fields and advance `updated_at` using UTC.
- [ ] Omitted fields remain unchanged and existing optional-field clearing behaviour is preserved.
- [ ] Repeated ERP updates create no additional customer records.
- [ ] Automated tests cover no-change and actual-change requests on both PATCH endpoints.
- [ ] The full regression suite passes and timestamp semantics are documented.

### Dependencies

- Agreement on the no-change comparison rule after input validation.
- Coordination with IMP-002 if persistence is introduced first, to avoid unnecessary database writes.

### Evidence

Baseline: the delivered ERP update feature and existing PATCH timestamp behaviour.
The baseline regression result does not establish no-change timestamp handling.
Completion evidence must include first and repeated responses, timestamp comparisons,
record counts, automated regression results and the implementation revision.
No completion evidence is recorded.

## IMP-004 — Validate Real ERP Integration

| Attribute | Value |
| --- | --- |
| Priority | Future |
| Type | Integration Validation / Operational Readiness |
| Status | Open |
| Related Incident | INC0010002 |

### Problem

The lab has validated local API behaviour using simulated ERP requests. It has not
tested a live ERP connector, its authentication, delivery behaviour or operational
failure handling.

### Business Impact

Passing local tests does not establish that a real ERP can transfer updates
reliably or that failures can be detected and recovered without duplicate records
or unintended changes.

### Proposed Solution

Define an integration contract and validate an actual connector against an
authorised ERP test environment using synthetic data. Agree field mapping,
authentication, timeouts, retry rules, duplicate prevention and monitoring with
the responsible owners. Perform end-to-end UAT and record outcomes separately
from simulated API testing. Record production readiness and approval decisions
separately from lab acceptance.

### Acceptance Criteria

- [ ] A real ERP test environment, connector, owners and data mapping are identified.
- [ ] Authentication is validated, including rejection of invalid or expired credentials where applicable.
- [ ] End-to-end data transfer updates the intended CRM customer and preserves its UUID and external ID.
- [ ] Error handling is verified for validation failures, unknown identifiers, conflicts and service unavailability.
- [ ] Timeouts and bounded retries are tested, including recovery after a temporary failure.
- [ ] Repeated or retried deliveries do not create duplicates or unintended business changes.
- [ ] End-to-end UAT records expected and actual results, defects and an explicit acceptance decision.
- [ ] Monitoring identifies failed synchronisations and supports investigation through traceable, sanitised evidence.
- [ ] The evidence explicitly labels simulated tests and real ERP integration tests separately.
- [ ] Any untested scenarios and operational limitations are recorded before a readiness recommendation.

### Dependencies

- Access to an authorised ERP test environment and an actual connector.
- An agreed authentication mechanism and integration contract.
- Suitable synthetic data, responsible technical and business owners, and monitoring access.
- Review of IMP-001, IMP-002 and IMP-003 against integration requirements.

### Evidence

**No live ERP connector has been tested.** The baseline of 32 passed with 1 warning
and local API demonstrations support simulated lab behaviour only. Completion
evidence must include the tested environment and connector version, sanitised
end-to-end results, authentication and recovery checks, UAT decisions and monitoring
evidence. No real ERP integration or production approval evidence is recorded.
