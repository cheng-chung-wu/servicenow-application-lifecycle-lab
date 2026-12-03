from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from crm_api.main import create_app


@pytest.fixture
def client(tmp_path):
    test_app = create_app(db_path=tmp_path / "crm.sqlite3")
    with TestClient(test_app) as test_client:
        yield test_client


def create(client, **overrides):
    return client.post("/customers", json={"name": "Ada Lovelace", "email": "Ada@example.com", **overrides})


def test_health_and_empty_list(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health").status_code == 200
    assert client.get("/customers").json() == []


def test_create_retrieve_and_list(client):
    response = create(client, company="Example", external_id="CRM-001")
    assert response.status_code == 201
    customer = response.json()
    assert UUID(customer["id"])
    assert customer["email"] == "Ada@example.com"
    assert customer["company"] == "Example"
    assert customer["external_id"] == "CRM-001"
    assert customer["created_at"] == customer["updated_at"]
    assert datetime.fromisoformat(customer["created_at"]).utcoffset() == timedelta(0)
    assert client.get(f"/customers/{customer['id']}").json() == customer
    assert client.get("/customers").json() == [customer]


def test_optional_fields_default_to_null(client):
    customer = create(client).json()
    assert customer["company"] is None
    assert customer["external_id"] is None


def test_partial_update_and_clear_optional_fields(client):
    original = create(client, company="Example", external_id="123").json()
    response = client.patch(f"/customers/{original['id']}", json={"name": "  Ada  "})
    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Ada"
    for field in ("id", "email", "company", "external_id", "created_at"):
        assert updated[field] == original[field]
    assert datetime.fromisoformat(updated["updated_at"]) >= datetime.fromisoformat(original["updated_at"])
    response = client.patch(f"/customers/{original['id']}", json={"company": None, "external_id": None})
    assert response.status_code == 200
    assert response.json()["company"] is None
    assert response.json()["external_id"] is None


def test_duplicate_email_on_create(client):
    create(client)
    response = create(client, email="ADA@EXAMPLE.COM")
    assert response.status_code == 409
    assert "Email" in response.json()["detail"]
    assert len(client.get("/customers").json()) == 1


def test_duplicate_email_update_is_atomic_and_own_email_allowed(client):
    first = create(client).json()
    second = create(client, email="other@example.com").json()
    path = f"/customers/{second['id']}"
    assert client.patch(path, json={"email": "ADA@example.com", "name": "Changed"}).status_code == 409
    assert client.get(path).json() == second
    response = client.patch(f"/customers/{first['id']}", json={"email": "ADA@EXAMPLE.COM"})
    assert response.status_code == 200
    assert response.json()["email"] == "ADA@EXAMPLE.COM"
    assert client.patch(path, json={"email": "new@example.com"}).status_code == 200


@pytest.mark.parametrize("payload", [
    {}, {"name": "Ada"}, {"email": "ada@example.com"},
    {"name": None, "email": "ada@example.com"},
    {"name": "  ", "email": "ada@example.com"},
    {"name": "A" * 101, "email": "ada@example.com"},
    {"name": "Ada", "email": "invalid"},
    {"name": "Ada", "email": "a b@example.com"},
    {"name": "Ada", "email": "ada@example.com", "unknown": True},
    {"name": "Ada", "email": "ada@example.com", "company": "x" * 151},
    {"name": "Ada", "email": "ada@example.com", "external_id": "x" * 151},
])
def test_invalid_create(client, payload):
    assert client.post("/customers", json=payload).status_code == 422
    assert client.get("/customers").json() == []


@pytest.mark.parametrize("payload", [
    {}, {"unknown": True}, {"name": None}, {"email": None},
    {"name": " "}, {"email": "bad"}, {"name": "x" * 101},
    {"company": "x" * 151}, {"external_id": "x" * 151}, {"id": str(uuid4())},
])
def test_invalid_patch(client, payload):
    original = create(client).json()
    path = f"/customers/{original['id']}"
    assert client.patch(path, json=payload).status_code == 422
    assert client.get(path).json() == original


@pytest.mark.parametrize("method", ["get", "patch"])
def test_unknown_customer(client, method):
    kwargs = {"json": {"name": "Ada"}} if method == "patch" else {}
    response = getattr(client, method)(f"/customers/{uuid4()}", **kwargs)
    assert response.status_code == 404
    assert response.json()["detail"] == "Customer not found"


@pytest.mark.parametrize("method", ["get", "patch"])
def test_invalid_customer_id(client, method):
    kwargs = {"json": {"name": "Ada"}} if method == "patch" else {}
    assert getattr(client, method)("/customers/not-a-uuid", **kwargs).status_code == 422
