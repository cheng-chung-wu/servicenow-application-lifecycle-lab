"""AC-01 persistence acceptance test for IMP-002."""

from contextlib import closing
from datetime import datetime
from pathlib import Path
import sqlite3

import pytest
from fastapi.testclient import TestClient

from crm_api import main
from crm_api.storage import StorageError


def test_customer_survives_application_restart(tmp_path):
    """PERSIST-001: a new app instance retrieves the unchanged customer."""
    db_path = tmp_path / "crm.sqlite3"
    first_app = main.create_app(db_path=db_path)

    with TestClient(first_app) as client:
        response = client.post(
            "/customers",
            json={
                "name": "Anna Müller",
                "email": "anna.mueller@example.com",
                "company": "Alpine Trading AG",
                "external_id": "ERP-PERSIST-001",
            },
        )
        assert response.status_code == 201
        original = response.json()

    second_app = main.create_app(db_path=db_path)
    with TestClient(second_app) as client:
        response = client.get(f"/customers/{original['id']}")
        assert response.status_code == 200
        retrieved = response.json()
        for field in ("id", "name", "email", "created_at", "updated_at"):
            assert retrieved[field] == original[field]
        assert retrieved == original


def test_application_rejects_incompatible_database_schema(tmp_path):
    """PERSIST-002: failed lifespan startup preserves incompatible data."""
    database_path = tmp_path / "incompatible.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())

    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("""
            CREATE TABLE customers (
                sequence INTEGER PRIMARY KEY,
                id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                company TEXT NULL,
                external_id TEXT COLLATE BINARY UNIQUE NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.execute(
            "INSERT INTO customers "
            "(id, name, email, company, external_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("00000000-0000-4000-8000-000000000002", "PERSIST-002 Customer",
             "persist002@example.com", "Original Company", "ERP-PERSIST-002",
             "2026-11-23T10:00:00+00:00", "2026-11-23T10:00:00+00:00"),
        )
        connection.commit()
        original_schema = connection.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
        ).fetchall()
        original_columns = connection.execute("PRAGMA table_info(customers)").fetchall()
        original_records = connection.execute("SELECT * FROM customers").fetchall()
        assert len(original_records) == 1

    test_app = main.create_app(db_path=database_path)
    with pytest.raises(StorageError, match="^Incompatible customer schema$"):
        with TestClient(test_app):
            pytest.fail("Application startup accepted an incompatible schema")

    with closing(sqlite3.connect(database_path)) as connection:
        assert connection.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'table' AND name = 'customers'"
        ).fetchone() == ("customers",)
        assert connection.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
        ).fetchall() == original_schema
        assert connection.execute("PRAGMA table_info(customers)").fetchall() == original_columns
        assert connection.execute("SELECT * FROM customers").fetchall() == original_records

    assert database_path.is_file()
    assert database_path.resolve().is_relative_to(tmp_path.resolve())


def test_database_lock_returns_safe_http_503(tmp_path):
    """PERSIST-003: real write contention returns a safe, recoverable 503."""
    database_path = tmp_path / "locked.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())
    test_app = main.create_app(db_path=database_path)
    payload = {
        "name": "Anna Müller",
        "email": "anna.persist003@example.com",
        "company": "Alpine Trading AG",
        "external_id": "ERP-PERSIST-003",
    }

    with TestClient(test_app) as client:
        with closing(sqlite3.connect(database_path)) as lock_connection:
            try:
                lock_connection.execute("BEGIN IMMEDIATE")
                response = client.post("/customers", json=payload)
                assert response.status_code == 503
                assert response.json() == {"detail": "Database temporarily unavailable"}
                assert str(database_path) not in response.text
                assert "database is locked" not in response.text.lower()
                assert "BEGIN IMMEDIATE" not in response.text
                assert "INSERT INTO" not in response.text
            finally:
                lock_connection.rollback()

        response = client.post("/customers", json=payload)
        assert response.status_code == 201
        assert response.json()["email"] == payload["email"]
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert listed.json() == [response.json()]


def test_uuid_patch_persists_after_application_restart(tmp_path):
    """PERSIST-004: UUID PATCH results survive a new application instance."""
    database_path = tmp_path / "crm.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())
    first_app = main.create_app(db_path=database_path)

    with TestClient(first_app) as client:
        response = client.post(
            "/customers",
            json={
                "name": "Anna Müller",
                "email": "anna.mueller@example.com",
                "company": "Alpine Trading AG",
                "external_id": "ERP-PERSIST-004",
            },
        )
        assert response.status_code == 201
        original = response.json()
        customer_id = original["id"]
        original_created_at = original["created_at"]
        original_updated_at = original["updated_at"]

        response = client.patch(
            f"/customers/{customer_id}",
            json={"name": "Anna Meier", "company": "Swiss Alpine Solutions AG"},
        )
        assert response.status_code == 200
        patched = response.json()
        assert patched["id"] == customer_id
        assert patched["created_at"] == original_created_at
        assert patched["name"] == "Anna Meier"
        assert patched["company"] == "Swiss Alpine Solutions AG"
        assert datetime.fromisoformat(patched["updated_at"]) > datetime.fromisoformat(original_updated_at)
        assert patched["email"] == original["email"]
        assert patched["external_id"] == original["external_id"]

    second_app = main.create_app(db_path=database_path)
    with TestClient(second_app) as client:
        response = client.get(f"/customers/{customer_id}")
        assert response.status_code == 200
        retrieved = response.json()
        assert retrieved == patched
        assert retrieved["id"] == customer_id
        assert retrieved["created_at"] == original_created_at
        assert retrieved["updated_at"] == patched["updated_at"]

        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert listed.json()[0]["id"] == customer_id
        assert listed.json() == [patched]


def test_erp_patch_persists_after_application_restart(tmp_path):
    """PERSIST-005: ERP PATCH results persist without creating a duplicate."""
    database_path = tmp_path / "crm.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())
    first_app = main.create_app(db_path=database_path)

    with TestClient(first_app) as client:
        response = client.post(
            "/customers",
            json={
                "name": "Anna Müller",
                "email": "anna.mueller@example.com",
                "company": "Alpine Trading AG",
                "external_id": "ERP-PERSIST-005",
            },
        )
        assert response.status_code == 201
        original = response.json()
        customer_id = original["id"]
        original_created_at = original["created_at"]
        original_updated_at = original["updated_at"]
        external_id = original["external_id"]

        response = client.patch(
            f"/erp/customers/{external_id}",
            json={"company": "Swiss Alpine Solutions AG"},
        )
        assert response.status_code == 200
        patched = response.json()
        assert patched["company"] == "Swiss Alpine Solutions AG"
        assert patched["id"] == customer_id
        assert patched["external_id"] == external_id
        assert patched["created_at"] == original_created_at
        assert datetime.fromisoformat(patched["updated_at"]) > datetime.fromisoformat(original_updated_at)
        assert patched["name"] == original["name"]
        assert patched["email"] == original["email"]

    second_app = main.create_app(db_path=database_path)
    with TestClient(second_app) as client:
        response = client.get(f"/customers/{customer_id}")
        assert response.status_code == 200
        retrieved = response.json()
        assert retrieved == patched
        assert retrieved["company"] == "Swiss Alpine Solutions AG"
        assert retrieved["id"] == customer_id
        assert retrieved["external_id"] == external_id
        assert retrieved["created_at"] == original_created_at
        assert retrieved["updated_at"] == patched["updated_at"]

        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert listed.json() == [patched]


def test_unicode_email_casefold_uniqueness(tmp_path):
    """PERSIST-006: Unicode email uniqueness preserves the original display value."""
    database_path = tmp_path / "crm.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())
    first_app = main.create_app(db_path=database_path)

    with TestClient(first_app) as client:
        response = client.post(
            "/customers",
            json={"name": "Unicode Customer", "email": "straße@example.com"},
        )
        assert response.status_code == 201
        original = response.json()
        assert original["email"] == "straße@example.com"

        response = client.post(
            "/customers",
            json={"name": "Duplicate Unicode Customer", "email": "STRASSE@example.com"},
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "Email already belongs to a customer"}

        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert listed.json()[0]["id"] == original["id"]
        assert listed.json()[0]["email"] == "straße@example.com"
        assert listed.json() == [original]

    second_app = main.create_app(db_path=database_path)
    with TestClient(second_app) as client:
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert listed.json()[0]["email"] == "straße@example.com"
        assert listed.json()[0]["id"] == original["id"]
        assert listed.json() == [original]


def test_unicode_email_patch_conflict_preserves_records(tmp_path):
    """PERSIST-007: Unicode email PATCH conflict preserves both persisted records."""
    database_path = tmp_path / "crm.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())
    first_app = main.create_app(db_path=database_path)

    with TestClient(first_app) as client:
        response = client.post(
            "/customers", json={"name": "Customer A", "email": "straße@example.com"},
        )
        assert response.status_code == 201
        customer_a = response.json()
        response = client.post(
            "/customers", json={"name": "Customer B", "email": "customer.b@example.com"},
        )
        assert response.status_code == 201
        customer_b = response.json()

        response = client.patch(
            f"/customers/{customer_b['id']}",
            json={"email": "STRASSE@example.com", "company": "Should Not Be Saved"},
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "Email already belongs to a customer"}

        for original in (customer_a, customer_b):
            response = client.get(f"/customers/{original['id']}")
            assert response.status_code == 200
            retrieved = response.json()
            assert retrieved == original
            assert retrieved["id"] == original["id"]
            assert retrieved["created_at"] == original["created_at"]
            assert retrieved["updated_at"] == original["updated_at"]
        assert customer_a["email"] == "straße@example.com"
        assert customer_b["email"] == "customer.b@example.com"
        assert customer_b["company"] is None

    second_app = main.create_app(db_path=database_path)
    with TestClient(second_app) as client:
        for original in (customer_a, customer_b):
            response = client.get(f"/customers/{original['id']}")
            assert response.status_code == 200
            assert response.json() == original

        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 2
        assert {customer["id"]: customer for customer in listed.json()} == {
            customer_a["id"]: customer_a,
            customer_b["id"]: customer_b,
        }


def test_explicit_db_path_overrides_environment(tmp_path, monkeypatch):
    """CONFIG-001: explicit configuration wins without creating database files."""
    environment_path = tmp_path / "environment.sqlite3"
    explicit_path = tmp_path / "explicit.sqlite3"
    assert environment_path.is_absolute()
    assert explicit_path.is_absolute()
    assert environment_path != explicit_path
    monkeypatch.setenv("CRM_DB_PATH", str(environment_path))

    app = main.create_app(db_path=explicit_path)

    assert app.state.db_path == explicit_path
    assert app.state.storage.db_path == explicit_path
    assert not explicit_path.exists()
    assert not environment_path.exists()


def test_environment_db_path_used_without_explicit_path(tmp_path, monkeypatch):
    """CONFIG-002: environment configuration is resolved without database I/O."""
    environment_path = tmp_path / "environment.sqlite3"
    assert environment_path.is_absolute()
    monkeypatch.setenv("CRM_DB_PATH", str(environment_path))
    assert not list(tmp_path.iterdir())

    app = main.create_app()

    assert app.state.db_path == environment_path
    assert app.state.storage.db_path == environment_path
    assert not environment_path.exists()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("mode", ["explicit", "environment"])
def test_relative_db_paths_resolve_against_project_root(tmp_path, monkeypatch, mode):
    """CONFIG-003: relative paths use the project root without database I/O."""
    project_root = Path(__file__).resolve().parents[1]
    relative_path = Path("config-test/relative.sqlite3")
    expected_path = (project_root / relative_path).resolve()
    cwd_path = (tmp_path / relative_path).resolve()
    monkeypatch.chdir(tmp_path)

    if mode == "explicit":
        monkeypatch.delenv("CRM_DB_PATH", raising=False)
        app = main.create_app(db_path=relative_path)
    else:
        monkeypatch.setenv("CRM_DB_PATH", str(relative_path))
        app = main.create_app()

    assert app.state.db_path == expected_path
    assert app.state.storage.db_path == expected_path
    assert app.state.db_path != cwd_path
    assert app.state.storage.db_path != cwd_path
    assert not list(tmp_path.iterdir())


def test_default_db_path_resolves_against_project_root(tmp_path, monkeypatch):
    """CONFIG-004: default path resolution does not initialise the lab database."""
    project_root = Path(__file__).resolve().parents[1]
    expected_path = (project_root / "data" / "crm.sqlite3").resolve()
    monkeypatch.delenv("CRM_DB_PATH", raising=False)
    monkeypatch.chdir(tmp_path)

    app = main.create_app()

    assert app.state.db_path == expected_path
    assert app.state.storage.db_path == expected_path
    cwd_path = (tmp_path / "data" / "crm.sqlite3").resolve()
    assert app.state.db_path != cwd_path
    assert app.state.storage.db_path != cwd_path
    assert not list(tmp_path.iterdir())


def test_environment_db_path_persists_across_app_restarts(tmp_path, monkeypatch):
    """CONFIG-005: environment-selected storage persists through app lifespans."""
    environment_path = tmp_path / "environment.sqlite3"
    assert environment_path.is_absolute()
    monkeypatch.setenv("CRM_DB_PATH", str(environment_path))
    assert not list(tmp_path.iterdir())

    app1 = main.create_app()
    assert app1.state.db_path == environment_path
    assert app1.state.storage.db_path == environment_path
    assert not environment_path.exists()
    with TestClient(app1) as client:
        response = client.post(
            "/customers",
            json={
                "name": "Environment Customer",
                "email": "environment.config005@example.com",
                "company": "Environment Company",
                "external_id": "ERP-CONFIG-005",
            },
        )
        assert response.status_code == 201
        original = response.json()

    assert environment_path.is_file()
    app2 = main.create_app()
    assert app2.state.db_path == environment_path
    assert app2.state.storage.db_path == environment_path
    with TestClient(app2) as client:
        response = client.get(f"/customers/{original['id']}")
        assert response.status_code == 200
        retrieved = response.json()
        assert retrieved == original
        for field in ("id", "created_at", "updated_at"):
            assert retrieved[field] == original[field]
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert listed.json() == [original]

    assert list(tmp_path.rglob("*.sqlite3")) == [environment_path]
    assert all(
        path.is_file() and path.name in {
            "environment.sqlite3", "environment.sqlite3-wal", "environment.sqlite3-shm",
        }
        for path in tmp_path.rglob("*")
    )


def test_external_id_conflict_contract_preserves_records(tmp_path):
    """PERSIST-008: POST/PATCH external-ID conflicts preserve persisted records."""
    database_path = tmp_path / "crm.sqlite3"
    assert database_path.resolve().is_relative_to(tmp_path.resolve())
    first_app = main.create_app(db_path=database_path)

    with TestClient(first_app) as client:
        response = client.post(
            "/customers",
            json={"name": "Customer A", "email": "customer.a@example.com", "external_id": "ERP-001"},
        )
        assert response.status_code == 201
        customer_a = response.json()
        response = client.post(
            "/customers",
            json={"name": "Customer B", "email": "customer.b@example.com", "external_id": "ERP-002"},
        )
        assert response.status_code == 201
        customer_b = response.json()

        response = client.post(
            "/customers",
            json={
                "name": "Duplicate Customer",
                "email": "duplicate@example.com",
                "external_id": "ERP-001",
            },
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "External ID already belongs to a customer"}

        response = client.patch(
            f"/customers/{customer_b['id']}",
            json={"external_id": "ERP-001", "company": "Should Not Be Saved"},
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "External ID already belongs to a customer"}

        for original in (customer_a, customer_b):
            response = client.get(f"/customers/{original['id']}")
            assert response.status_code == 200
            retrieved = response.json()
            assert retrieved == original
            for field in ("id", "external_id", "created_at", "updated_at", "company"):
                assert retrieved[field] == original[field]

        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 2
        assert {customer["id"]: customer for customer in listed.json()} == {
            customer_a["id"]: customer_a,
            customer_b["id"]: customer_b,
        }

    second_app = main.create_app(db_path=database_path)
    with TestClient(second_app) as client:
        for original in (customer_a, customer_b):
            response = client.get(f"/customers/{original['id']}")
            assert response.status_code == 200
            assert response.json() == original

        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == 2
        assert {customer["id"]: customer for customer in listed.json()} == {
            customer_a["id"]: customer_a,
            customer_b["id"]: customer_b,
        }
