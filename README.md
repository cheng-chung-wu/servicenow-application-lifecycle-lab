# CRM Application Lifecycle Lab

An interview portfolio project that pairs a local FastAPI CRM with simulated
application management workflows in a ServiceNow Personal Developer Instance (PDI).
The API implements customer management, ERP-style updates by external ID, and local
SQLite persistence. The PDI exercises use simulated incidents and management decisions.

## Lab phases

| Phase | Scope and evidence |
| --- | --- |
| 01 CRM Baseline | Local customer API, validation, and regression tests. The [original v1 UAT report](docs/uat/CRM_API_UAT_Report_v1.md) records the historical 6/6 manual PASS for the v1 test set. |
| 02 ServiceNow Integration | PDI setup and a simulated ERP-to-CRM scenario. The ERP-style PATCH endpoint runs locally. No live ServiceNow or ERP connector is implemented. See the [step-by-step exercise](docs/CRM_Exercise_StepByStep.md) and [exercise log](docs/CRM_Exercise_Log_2026-11-16.md). |
| 03 Incident/Problem/Change Management | Simulated ITSM records and technical investigation. The exercise log records the reported resolution of incident `INC0010002` in the PDI. See the [exercise log](docs/CRM_Exercise_Log_2026-11-16.md) and [technical improvement backlog](docs/ERP_CRM_Improvement_Backlog.md). |
| 04 UAT & Release Management | Automated persistence coverage and a simulated NO-GO decision. Manual persistence case `UAT-V2-006` is unverified, `UAT-DEF-001` remains open, and formal Business UAT sign-off is outstanding. See the [IMP-002 requirements and evidence](docs/IMP-002_SQLite_Persistence_Requirements.md) and [demo supporting document](docs/CRM_Application_Lifecycle_Demo_Support.md). |
| 05 Application Operations | Local HTTP 200 liveness endpoint, a Postman Mock Server incident exercise using scripted HTTP 200/503 responses, and automated SQLite recovery experiments. Operational backup/restore procedures and automated monitoring remain outstanding. See the [demo runbook](docs/CRM_Application_Lifecycle_Demo_Support.md#3-crm-api--operational-runbook-v1). |
| 06 Interview Demo Package | The [demo supporting document](docs/CRM_Application_Lifecycle_Demo_Support.md) brings together UAT evidence, the simulated release decision, the runbook, and the continuous improvement register. |

## Documentation references

Use the [demo supporting document](docs/CRM_Application_Lifecycle_Demo_Support.md)
as the primary reference for current lifecycle status, UAT, the simulated release
decision, and the operational runbook. The
[IMP-002 requirements and evidence](docs/IMP-002_SQLite_Persistence_Requirements.md)
detail the current SQLite implementation and verified test coverage.

The [16 November exercise log](docs/CRM_Exercise_Log_2026-11-16.md) and
[step-by-step exercise record](docs/CRM_Exercise_StepByStep.md) are historical
records and may describe earlier project states.

## Technology
- ServiceNow Personal Developer Instance
- Python and FastAPI
- SQLite through Python's standard-library `sqlite3`
- pytest
- OpenAI Codex
- Git and GitHub

## Local setup

Use Python 3.11 or later and a project-local virtual environment. SQLite
contention handling relies on `sqlite3.Error.sqlite_errorcode`, introduced in
Python 3.11. The regression run below used Python 3.14.2.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn crm_api.main:app --reload
```

If `.venv` already exists, activate it instead of creating it again.
The API runs at http://127.0.0.1:8000. Interactive API documentation is available
at http://127.0.0.1:8000/docs.

## Database configuration and startup

Each application has its own `CustomerStorage` instance. Database path precedence is:

1. Explicit `create_app(db_path=...)` when constructing an application in Python.
2. The `CRM_DB_PATH` environment variable.
3. `<project root>/data/crm.sqlite3`.

Relative paths resolve against the project root, not the current working directory.
An empty or whitespace-only `CRM_DB_PATH` is rejected. To select a different local
database when starting the server from the project root:

```sh
CRM_DB_PATH=data/demo.sqlite3 python -m uvicorn crm_api.main:app --reload
```

Importing the module or calling the factory does not initialise the database.
FastAPI lifespan startup creates the parent directory and schema for a new database,
or validates an existing schema, then configures WAL mode. Initialisation errors or
incompatible schemas prevent startup; existing records are not cleared or migrated.

A newly initialised database starts empty. Committed records persist across restarts
and development reloads when the same database path is used. Existing records from
the former in-memory implementation are not imported.

## API usage

| Method | Path | Result |
| --- | --- | --- |
| GET | `/health` | 200 with `{"status": "ok"}` (liveness only) |
| POST | `/customers` | 201 with the created customer |
| GET | `/customers` | 200 with customers in insertion order; empty for a new database |
| GET | `/customers/{customer_id}` | 200 with one customer |
| PATCH | `/customers/{customer_id}` | 200 with the updated customer |
| PATCH | `/erp/customers/{external_id}` | 200 with the existing customer after a company update |

Create a customer:

```sh
curl -X POST http://127.0.0.1:8000/customers \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada Lovelace","email":"Ada@example.com","company":"Example","external_id":"CRM-001"}'
```

Use the returned UUID to retrieve or update the customer:

```sh
curl http://127.0.0.1:8000/customers
curl http://127.0.0.1:8000/customers/REPLACE_WITH_UUID
curl -X PATCH http://127.0.0.1:8000/customers/REPLACE_WITH_UUID \
  -H 'Content-Type: application/json' \
  -d '{"company":"Updated company"}'
```

For a customer with external ID `CRM-001`, simulate an ERP company update:

```sh
curl -X PATCH http://127.0.0.1:8000/erp/customers/CRM-001 \
  -H 'Content-Type: application/json' \
  -d '{"company":"Updated company"}'
```

The ERP endpoint accepts only a required, non-blank company of at most 150 characters.
It updates an existing customer without creating one; an unknown external ID returns
404. These local requests simulate ERP updates, rather than a live ERP connector.

Customers have a generated UUID, required name and email, optional company and
external ID, and generated UTC creation/update timestamps. Names are trimmed and
limited to 100 characters; email is limited to 254 characters. Company and external
ID are limited to 150 characters. Email uses a basic format check requiring a
non-whitespace local part and a dotted domain; it does not verify mailbox existence
or implement full RFC email validation.

Email uniqueness uses Python `casefold()`, while the supplied spelling/casing is
preserved for display. External IDs are optional, but non-null values must be unique
across customers. Matching is exact and case-sensitive; multiple customers may have
null external IDs. `POST /customers` returns HTTP 409 for a duplicate non-null
external ID. `PATCH /customers/{customer_id}` returns HTTP 409 when assigning an
external ID already owned by another customer. A customer may retain its own
existing external ID.
UUID-based PATCH preserves omitted fields; send `null` to clear company or external ID.
Name and email cannot be null. IDs and timestamps cannot be set by clients.

Errors use FastAPI's `detail` response field: unknown customers return 404,
duplicate emails return 409, and invalid inputs (including unknown fields,
malformed UUIDs and empty PATCH bodies) return 422.

## SQLite operations and data protection

Each storage operation opens and closes its own connection. Writes use
`BEGIN IMMEDIATE`, commit on success and roll back active transactions on failure.
Connections use a 5-second lock timeout; there is no automatic application-level retry.

Temporary database contention returns HTTP 503:

```json
{"detail": "Database temporarily unavailable"}
```

Unexpected storage failures mapped to HTTP 500 return:

```json
{"detail": "Customer storage operation failed"}
```

Public storage-error responses omit SQL and database paths; internal logs retain
diagnostic error categories/codes. Startup failures stop the application rather than
returning a request-level response.

The implemented `GET /health` returns HTTP 200 with `{"status": "ok"}` when
the handler responds. This liveness check does not verify SQLite availability
or overall business functionality. The HTTP 503 in the runbook exercise came
from Postman Mock Server. The actual CRM API can return HTTP 503 for temporary
SQLite contention on a request that uses storage. The liveness handler does
not access storage.

WAL mode can create `-wal` and `-shm` companion files beside the database. `.gitignore`
excludes `*.sqlite3`, `*.db` and their corresponding WAL/SHM files. Keep local customer
data and backups out of commits; Git ignore is not backup, encryption or access control.
Use synthetic customer data for this lab.

## Testing

The 01 December 2026 regression run at `66afb5c` reported **58 passed and
1 TestClient deprecation warning** on Python 3.14.2.

With the virtual environment activated, run from the project root:

```sh
python -m pytest -q
```

For a run without bytecode writes or pytest's cache provider:

```sh
.venv/bin/python -B -m pytest -p no:cacheprovider -q
```

API tests use FastAPI TestClient context managers to execute lifespan events, without
a running server. Database tests use isolated pytest `tmp_path` SQLite files, with
explicit paths or temporary environment settings; they do not use the lab database.

- `tests/test_customers.py` and `tests/test_erp_sync.py`: existing API regression
  coverage, including validation, partial updates and uniqueness.
- `tests/test_persistence.py`: creation and PATCH persistence across app instances,
  Unicode email/conflict preservation, incompatible-schema startup rejection,
  real write-lock/503 recovery and database configuration tests.
- `tests/test_storage.py`: direct storage persistence, conflict rejection and rollback
  after a successful SQL write followed by a conversion failure.
- [Backup and restore tests](tests/test_backup_restore.py) cover capturing committed
  WAL data and starting the API from a restored copy. The
  [snapshot experiment](tests/test_backup_snapshot.py) checks backup behavior
  with an active read snapshot. These tests use temporary SQLite files.

For manual restart verification, create a synthetic customer through `/docs`, record
its UUID and full response, stop and restart the server using the same database path,
then retrieve that UUID and compare fields and timestamps. Record the result under
`UAT-V2-006`, which remains open for manual verification.

## Backup and Restore

Automated tests verify backup and restore scenarios on temporary databases. An
operational procedure and a rehearsal on the lab database remain outstanding. The
planned approach uses `sqlite3.Connection.backup()` to create a separate SQLite backup file,
validate it and retain the last verified backup without overwriting it.

In WAL mode, committed changes may still reside in the WAL file. Copying only the
main database while it is in use can omit those changes and is not the planned backup
method. Do not independently discard WAL/SHM files from an active database.

Restore requires stopping all database users, including the server/reloader and other
tools, and closing connections. Preserve a recoverable copy of the current state,
restore the selected backup with consistent handling of old companion files, then
validate schema and data integrity before application/API verification. Detailed
commands and recovery evidence remain pending; no backup script, scheduled backup
or backup/restore API is provided.

## Troubleshooting

On Apple Silicon, an incompatible-architecture error from `pydantic_core` indicates
that Python and its binary packages need matching architectures. Prefer a matching
native environment. If deliberately using an Intel environment with Rosetta available,
the earlier lab workaround was `arch -x86_64 .venv/bin/python -m pytest -q`, or
`arch -x86_64 .venv/bin/python -m uvicorn crm_api.main:app --reload` for startup.
The current dependencies also emit a TestClient deprecation warning about `httpx`;
the tests still pass with the preserved dependency pins.

## Architecture and limitations

- `crm_api/main.py`: app factory, lifespan, routes and storage-error HTTP mapping.
- `crm_api/models.py`: Pydantic input validation and customer response models.
- `crm_api/storage.py`: SQLite schema, connections, transactions and uniqueness checks.

The application uses a local SQLite database file with WAL companions. Schema
validation is conservative and may reject equivalent schemas written differently.
There is no schema migration framework or automatic repair of incompatible databases.
Reverting to the former in-memory application does not make it read SQLite records;
preserving the database is necessary for later recovery, but is not a tested rollback plan.

Repeated successful PATCH requests still advance `updated_at`, even if business
values are unchanged; IMP-003 is not implemented. There is no authentication,
pagination or live ServiceNow/ERP integration. Operational disaster recovery,
crash recovery, high-load and multi-worker operation remain unverified. Production
readiness and deployment are outside the verified lab scope.
