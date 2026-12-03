"""Focused smoke test for IMP-002 SQLite storage."""

from datetime import timedelta
from contextlib import closing
import sqlite3
from uuid import UUID

import pytest

from crm_api.models import Customer, CustomerCreate, CustomerUpdate
from crm_api.storage import CustomerStorage, DuplicateEmail, StorageError


def test_customer_persists_across_storage_instances(tmp_path):
    """STORAGE-001: two storage instances read the same persisted record."""
    db_path = tmp_path / "crm.sqlite3"
    first_storage = CustomerStorage(db_path)
    assert first_storage.db_path.resolve() == db_path.resolve()
    assert not db_path.exists()
    first_storage.initialise()

    payload = CustomerCreate(
        name="Anna Müller",
        email="Anna.Mueller@example.com",
        company="Alpine Trading AG",
        external_id="ERP-STORAGE-001",
    )
    created = first_storage.create_customer(payload)
    assert isinstance(created, Customer)
    assert isinstance(created.id, UUID)
    assert created.name == payload.name
    assert created.email == payload.email
    assert created.company == payload.company
    assert created.external_id == payload.external_id
    assert created.created_at.utcoffset() == timedelta(0)
    assert created.updated_at.utcoffset() == timedelta(0)
    assert created.created_at == created.updated_at

    second_storage = CustomerStorage(db_path)
    assert second_storage.db_path.resolve() == db_path.resolve()
    second_storage.initialise()
    retrieved = second_storage.get_customer(created.id)

    assert retrieved.id == created.id
    assert retrieved.name == created.name
    assert retrieved.email == created.email
    assert retrieved.company == created.company
    assert retrieved.external_id == created.external_id
    assert retrieved.created_at == created.created_at
    assert retrieved.updated_at == created.updated_at

    assert db_path.is_file()
    assert db_path.resolve().is_relative_to(tmp_path.resolve())
    assert all(path.resolve().is_relative_to(tmp_path.resolve()) for path in tmp_path.iterdir())


def test_duplicate_email_update_preserves_customer_records(tmp_path):
    """STORAGE-002: a rejected email update leaves persisted records unchanged."""
    db_path = tmp_path / "crm.sqlite3"
    storage = CustomerStorage(db_path)
    storage.initialise()
    customer_a = storage.create_customer(CustomerCreate(
        name="Anna Müller",
        email="anna.mueller@example.com",
        company="Original Company",
    ))
    customer_b = storage.create_customer(CustomerCreate(
        name="Peter Meier",
        email="peter.meier@example.com",
    ))

    with pytest.raises(DuplicateEmail):
        storage.update_customer(
            customer_a.id,
            CustomerUpdate(company="Changed Company", email=customer_b.email),
        )

    retrieved_a = storage.get_customer(customer_a.id)
    assert retrieved_a.company == "Original Company"
    assert retrieved_a.email == customer_a.email
    assert retrieved_a.updated_at == customer_a.updated_at
    assert retrieved_a.id == customer_a.id
    assert retrieved_a == customer_a
    assert storage.get_customer(customer_b.id) == customer_b

    reopened = CustomerStorage(db_path)
    reopened.initialise()
    assert reopened.get_customer(customer_a.id) == customer_a


def test_update_rolls_back_after_successful_sql_write(tmp_path):
    """STORAGE-003: read-back failure rolls back a completed SQL UPDATE."""
    db_path = tmp_path / "crm.sqlite3"
    storage = CustomerStorage(db_path)
    storage.initialise()
    original = storage.create_customer(CustomerCreate(
        name="Anna Müller",
        email="Anna.Mueller@example.com",
        company="Original Company",
        external_id="ERP-STORAGE-003",
    ))

    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        original_row = dict(connection.execute(
            "SELECT * FROM customers WHERE id = ?", (str(original.id),)
        ).fetchone())

    try:
        with closing(sqlite3.connect(db_path)) as connection:
            connection.execute("""
                CREATE TRIGGER storage_003_invalid_timestamp
                AFTER UPDATE OF company ON customers
                WHEN NEW.company = 'STORAGE-003 Trigger Company'
                BEGIN
                    UPDATE customers SET updated_at = 'STORAGE-003-invalid-timestamp'
                    WHERE id = NEW.id;
                END
            """)
            connection.commit()

        with pytest.raises(StorageError) as captured:
            storage.update_customer(
                original.id,
                CustomerUpdate(company="STORAGE-003 Trigger Company"),
            )
        assert str(captured.value) == "Invalid stored customer data"
        assert isinstance(captured.value.__cause__, ValueError)
        assert "STORAGE-003-invalid-timestamp" in str(captured.value.__cause__)

        with closing(sqlite3.connect(db_path)) as connection:
            connection.row_factory = sqlite3.Row
            retrieved_row = dict(connection.execute(
                "SELECT * FROM customers WHERE id = ?", (str(original.id),)
            ).fetchone())
        assert retrieved_row == original_row
    finally:
        with closing(sqlite3.connect(db_path)) as connection:
            connection.execute("DROP TRIGGER IF EXISTS storage_003_invalid_timestamp")
            connection.commit()

    reopened = CustomerStorage(db_path)
    reopened.initialise()
    assert reopened.get_customer(original.id) == original
