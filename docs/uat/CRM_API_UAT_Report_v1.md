# CRM API v1 — UAT Test Report

## 1. Document information and version

| Item | Detail |
| --- | --- |
| Programme | ServiceNow Application Lifecycle Lab |
| Project | CRM API v1 |
| Document version | 1.0 |
| Test date | 15 November 2026 |
| Report status | Lab UAT results recorded; acceptance recommended |
| Manual evidence source | User-reported results from Swagger UI testing |
| Approval status | No formal business approval recorded |

## 2. Objective and scope

Assess whether the initial CRM API supports the customer operations and error
handling needed for the lab's subsequent CRM synchronisation incident exercise.

The six manual tests cover customer creation, retrieval, partial update,
case-insensitive duplicate email rejection, invalid email rejection and handling
of an unknown customer. They also assess data preservation and availability as
reported for those scenarios.

This report does not establish acceptance of untested scenarios, ServiceNow
integration, security, performance, resilience or production operation.

## 3. Test environment

| Item | Detail |
| --- | --- |
| Application | Local FastAPI CRM API v1 |
| Python | 3.14 |
| Operating system | macOS ARM64 |
| Storage | In-memory dictionary |
| Manual test method | Swagger UI |
| Automated regression result | 31 passed; 1 dependency deprecation warning |

The manual results below were supplied by the user. No manual test session was
independently observed or captured for this report. No screenshots, raw response
payloads or manual execution logs were supplied.

Separately, the preceding implementation session captured an automated pytest
result of 31 passed and one dependency deprecation warning. That result is
independent of the user-reported manual evidence; the tests were not rerun for
this report. The successful automated run used Intel compatibility mode because
the existing environment's Pydantic binary did not match native ARM64 execution.

## 4. Test case summary table

All actual status codes and manual outcomes in this table are user-reported.

| Test ID | Test case | Expected HTTP status | Actual HTTP status | Result |
| --- | --- | --- | --- | --- |
| UAT-001 | Create Customer | 201 | 201 | PASS |
| UAT-002 | Retrieve Customer | 200 | 200 | PASS |
| UAT-003 | Update Customer | 200 | 200 | PASS |
| UAT-004 | Duplicate Email | 409 | 409 | PASS |
| UAT-005 | Invalid Email | 422 | 422 | PASS |
| UAT-006 | Customer Not Found | 404 | 404 | PASS |

**Reported manual outcome:** 6 executed, 6 passed, 0 failed.

## 5. Detailed test evidence and observations

The observations below record the user's account of manual testing. They are
not independently captured response evidence. Exact input values, customer IDs
and timestamps are not available in the supplied results.

### UAT-001 — Create Customer

- Operation: `POST /customers`.
- Expected: HTTP 201 with the created customer.
- Reported actual: HTTP 201; customer fields, ID and creation time returned.
- Result: **PASS**.

### UAT-002 — Retrieve Customer

- Operation: `GET /customers/{customer_id}`.
- Expected: HTTP 200 with the stored customer, without changing timestamps.
- Reported actual: HTTP 200; fields matched and timestamps were unchanged.
- Result: **PASS**.

### UAT-003 — Update Customer

- Operation: `PATCH /customers/{customer_id}`, followed by retrieval.
- Expected: HTTP 200; company updated, other customer fields preserved and
  `updated_at` increased.
- Reported actual: HTTP 200; company updated, other fields unchanged and
  `updated_at` increased. A subsequent GET confirmed the change.
- Result: **PASS**.

### UAT-004 — Duplicate Email

- Operation: Attempt to create a customer using an existing email with different
  letter casing.
- Expected: HTTP 409; no additional customer and no change to the original.
- Reported actual: HTTP 409; duplicate rejected case-insensitively, no new record
  created and original record unchanged.
- Result: **PASS**.

### UAT-005 — Invalid Email

- Operation: Attempt to create a customer with an invalid email.
- Expected: HTTP 422; no new customer and existing records preserved.
- Reported actual: HTTP 422; invalid email rejected, no new record created and
  existing records unchanged.
- Result: **PASS**.

### UAT-006 — Customer Not Found

- Operation: Retrieve an unknown customer.
- Expected: HTTP 404 with a clear error and no unrelated customer data.
- Reported actual: HTTP 404; clear error message, no unrelated customer data
  returned and API remained available.
- Result: **PASS**.

## 6. Defect summary

**Zero defects were reported during these six manual tests.** This is a statement
about the reported test outcomes, not a claim that the application has no defects.
No defect records or formal defect triage evidence were supplied.

The automated run emitted one dependency deprecation warning concerning
TestClient's use of `httpx`. It did not prevent the 31 automated tests from passing.
The warning is a dependency maintenance observation, separate from the six manual
test outcomes.

## 7. Known limitations and residual risks

- Manual evidence consists of user-reported observations. Without captured inputs
  and responses, exact executions cannot be independently reproduced from this
  report alone.
- In-memory records are lost on restart or development reload. Separate server
  processes do not share records; the current lab should use a single worker.
- Native automated execution in the existing ARM64 environment encountered an
  incompatible Intel Pydantic binary. Compatibility mode enabled the successful
  regression run; environment consistency remains a maintenance item.
- The dependency deprecation warning remains unresolved.
- Email validation is a basic format check; it does not confirm mailbox existence
  or provide full RFC email validation.
- These manual tests do not cover every validation rule, duplicate email updates,
  health and list endpoints, concurrency, security or performance. Automated
  coverage provides additional checks but does not replace wider acceptance work.
- Authentication, durable storage and ServiceNow integration are outside this
  version's implemented scope. Production readiness has not been assessed.

## 8. UAT conclusion and recommendation

All six user-reported manual tests passed with the expected HTTP status codes.
The separately captured automated regression run passed 31 tests with one
dependency deprecation warning. These results support acceptance of CRM API v1
for the tested local lab workflows.

Recommend proceeding to the next lab stage, subject to the documented limitations
and residual risks. This is a **lab acceptance recommendation**, not production
release authorisation. No formal business approval or release sign-off is recorded.

## 9. Next steps

1. Retain reproducible inputs and sanitised response evidence in future UAT runs,
   including execution time and the tested source revision.
2. Align the local Python environment and binary dependencies with the intended
   architecture, and review the TestClient dependency deprecation warning.
3. Extend manual acceptance coverage to remaining validation rules, duplicate
   email updates, and health and customer-list endpoints.
4. Define the CRM synchronisation incident scenario, expected ServiceNow ITSM
   workflow, recovery criteria and regression checks.
5. Repeat relevant UAT and automated regression testing after subsequent changes;
   record any defects and their resolution evidence.
