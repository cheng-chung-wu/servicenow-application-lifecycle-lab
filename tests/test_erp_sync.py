"""Acceptance test for the proposed ERP update-by-external-ID endpoint."""

import pytest
from fastapi.testclient import TestClient

from crm_api.main import create_app


@pytest.fixture
def client(tmp_path):
    test_app = create_app(db_path=tmp_path / "crm.sqlite3")
    with TestClient(test_app) as test_client:
        yield test_client


def test_erp_sync_updates_existing_customer_without_duplicate(client):
    response = client.post(
        "/customers",
        json={
            "name": "Anna Müller",
            "email": "anna.mueller@example.com",
            "company": "Alpine Trading AG",
            "external_id": "ERP-1001",
        },
    )
    assert response.status_code == 201
    original = response.json()
    before = client.get("/customers")
    assert before.status_code == 200
    original_count = len(before.json())
    assert original_count == 1

    response = client.patch(
        "/erp/customers/ERP-1001",
        json={"company": "Swiss Alpine Solutions AG"},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["company"] == "Swiss Alpine Solutions AG"
    assert updated["id"] == original["id"]

    retrieved = client.get(f"/customers/{original['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["company"] == "Swiss Alpine Solutions AG"
    assert retrieved.json()["id"] == original["id"]

    after = client.get("/customers")
    assert after.status_code == 200
    assert len(after.json()) == original_count
    assert after.json()[0]["id"] == original["id"]


def test_create_customer_rejects_duplicate_external_id(client):
    response = client.post(
        "/customers",
        json={
            "name": "Anna Müller",
            "email": "anna.mueller@example.com",
            "external_id": "ERP-1001",
        },
    )
    assert response.status_code == 201
    original = response.json()

    response = client.post(
        "/customers",
        json={
            "name": "Peter Meier",
            "email": "peter.meier@example.com",
            "external_id": "ERP-1001",
        },
    )
    assert response.status_code == 409

    listed = client.get("/customers")
    assert listed.status_code == 200
    assert listed.json() == [original]
    assert listed.json()[0]["external_id"] == "ERP-1001"


def test_update_customer_rejects_duplicate_external_id(client):
    response = client.post(
        "/customers",
        json={
            "name": "Anna Müller",
            "email": "anna.mueller@example.com",
            "external_id": "ERP-1001",
        },
    )
    assert response.status_code == 201
    customer_a = response.json()

    response = client.post(
        "/customers",
        json={
            "name": "Peter Meier",
            "email": "peter.meier@example.com",
            "external_id": "ERP-1002",
        },
    )
    assert response.status_code == 201
    customer_b = response.json()

    response = client.patch(
        f"/customers/{customer_b['id']}",
        json={"external_id": "ERP-1001", "name": "Peter Keller"},
    )
    assert response.status_code == 409

    retrieved_a = client.get(f"/customers/{customer_a['id']}")
    assert retrieved_a.status_code == 200
    assert retrieved_a.json()["external_id"] == "ERP-1001"
    assert retrieved_a.json()["id"] == customer_a["id"]
    assert retrieved_a.json() == customer_a

    retrieved_b = client.get(f"/customers/{customer_b['id']}")
    assert retrieved_b.status_code == 200
    assert retrieved_b.json()["external_id"] == "ERP-1002"
    assert retrieved_b.json()["id"] == customer_b["id"]
    assert retrieved_b.json() == customer_b


def test_multiple_customers_can_have_null_external_id(client):
    response = client.post(
        "/customers",
        json={
            "name": "Anna Müller",
            "email": "anna.mueller@example.com",
            "external_id": None,
        },
    )
    assert response.status_code == 201
    customer_a = response.json()

    response = client.post(
        "/customers",
        json={
            "name": "Peter Meier",
            "email": "peter.meier@example.com",
            "external_id": None,
        },
    )
    assert response.status_code == 201
    customer_b = response.json()

    assert customer_a["id"] != customer_b["id"]
    assert customer_a["external_id"] is None
    assert customer_b["external_id"] is None

    listed = client.get("/customers")
    assert listed.status_code == 200
    stored = {customer["id"]: customer for customer in listed.json()}
    assert len(stored) == 2
    assert len(listed.json()) == 2
    assert stored[customer_a["id"]] == customer_a
    assert stored[customer_b["id"]] == customer_b


def test_update_customer_can_retain_own_external_id(client):
    response = client.post(
        "/customers",
        json={
            "name": "Anna Müller",
            "email": "anna.mueller@example.com",
            "external_id": "ERP-1001",
        },
    )
    assert response.status_code == 201
    original = response.json()

    response = client.patch(
        f"/customers/{original['id']}",
        json={"name": "Anna Meier", "external_id": "ERP-1001"},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Anna Meier"
    assert updated["external_id"] == "ERP-1001"
    assert updated["id"] == original["id"]

    listed = client.get("/customers")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json() == [updated]


def test_external_id_uniqueness_is_case_sensitive(client):
    response = client.post(
        "/customers",
        json={
            "name": "Anna Müller",
            "email": "anna.mueller@example.com",
            "external_id": "ERP-1001",
        },
    )
    assert response.status_code == 201
    customer_a = response.json()

    response = client.post(
        "/customers",
        json={
            "name": "Peter Meier",
            "email": "peter.meier@example.com",
            "external_id": "erp-1001",
        },
    )
    assert response.status_code == 201
    customer_b = response.json()

    assert customer_a["id"] != customer_b["id"]
    assert customer_a["external_id"] == "ERP-1001"
    assert customer_b["external_id"] == "erp-1001"

    listed = client.get("/customers")
    assert listed.status_code == 200
    assert len(listed.json()) == 2
    stored = {customer["id"]: customer for customer in listed.json()}
    assert stored[customer_a["id"]] == customer_a
    assert stored[customer_b["id"]] == customer_b
