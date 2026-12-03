"""FastAPI customer API backed by app-local SQLite storage."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from crm_api.models import Customer, CustomerCreate, CustomerUpdate, ERPCompanyUpdate
from crm_api.storage import (
    AmbiguousExternalID,
    CustomerNotFound,
    CustomerStorage,
    DuplicateEmail,
    DuplicateExternalID,
    StorageError,
    StorageUnavailable,
)


def create_app(db_path: Path | None = None) -> FastAPI:
    """Configure an app without opening its database until lifespan startup."""
    project_root = Path(__file__).resolve().parents[1]
    if db_path is None:
        configured_path = os.environ.get("CRM_DB_PATH", "data/crm.sqlite3")
        if not configured_path.strip():
            raise ValueError("CRM_DB_PATH must not be empty")
        db_path = Path(configured_path)
    else:
        db_path = Path(db_path)
    if not db_path.is_absolute():
        db_path = project_root / db_path
    storage = CustomerStorage(db_path)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        storage.initialise()
        yield

    app = FastAPI(title="CRM Lifecycle Lab API", lifespan=lifespan)
    app.state.storage = storage
    app.state.db_path = storage.db_path

    @app.exception_handler(StorageError)
    async def storage_error_handler(request: Request, exc: StorageError) -> JSONResponse:
        if isinstance(exc, CustomerNotFound):
            status, detail = 404, "Customer not found"
        elif isinstance(exc, DuplicateEmail):
            status, detail = 409, "Email already belongs to a customer"
        elif isinstance(exc, DuplicateExternalID):
            status, detail = 409, "External ID already belongs to a customer"
        elif isinstance(exc, AmbiguousExternalID):
            status, detail = 409, "External ID matches multiple customers"
        elif isinstance(exc, StorageUnavailable):
            status, detail = 503, "Database temporarily unavailable"
        else:
            status, detail = 500, "Customer storage operation failed"
        return JSONResponse(status_code=status, content={"detail": detail})

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/customers", response_model=Customer, status_code=201)
    def create_customer(payload: CustomerCreate) -> Customer:
        return storage.create_customer(payload)

    @app.get("/customers", response_model=list[Customer])
    def list_customers() -> list[Customer]:
        return storage.list_customers()

    @app.get("/customers/{customer_id}", response_model=Customer)
    def get_customer(customer_id: UUID) -> Customer:
        return storage.get_customer(customer_id)

    @app.patch("/customers/{customer_id}", response_model=Customer)
    def update_customer(customer_id: UUID, payload: CustomerUpdate) -> Customer:
        return storage.update_customer(customer_id, payload)

    @app.patch("/erp/customers/{external_id}", response_model=Customer)
    def update_erp_customer(external_id: str, payload: ERPCompanyUpdate) -> Customer:
        return storage.update_erp_customer(external_id, payload)

    return app


app = create_app()
