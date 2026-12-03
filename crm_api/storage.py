"""SQLite customer storage; construction and import perform no filesystem I/O."""

from contextlib import contextmanager
from datetime import datetime, timezone
import logging
from pathlib import Path
import sqlite3
from typing import Iterator
from uuid import UUID, uuid4

from pydantic import ValidationError

from crm_api.models import Customer, CustomerCreate, CustomerUpdate, ERPCompanyUpdate

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Unexpected storage failure; safe for a generic server-error response."""


class CustomerNotFound(StorageError):
    def __init__(self) -> None:
        super().__init__("Customer not found")


class DuplicateEmail(StorageError):
    def __init__(self) -> None:
        super().__init__("Email already belongs to a customer")


class DuplicateExternalID(StorageError):
    def __init__(self) -> None:
        super().__init__("External ID already belongs to a customer")


class AmbiguousExternalID(StorageError):
    def __init__(self) -> None:
        super().__init__("External ID matches multiple customers")


class StorageUnavailable(StorageError):
    """Temporary database contention; no automatic retry is performed."""


_SCHEMA = """
CREATE TABLE customers (
    sequence INTEGER PRIMARY KEY,
    id TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    email_key TEXT COLLATE BINARY NOT NULL UNIQUE,
    company TEXT NULL,
    external_id TEXT COLLATE BINARY UNIQUE NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""
_FIELDS = "id, name, email, company, external_id, created_at, updated_at"
_COLUMNS = (
    ("sequence", "INTEGER", 0, 1),
    ("id", "TEXT", 1, 0),
    ("name", "TEXT", 1, 0),
    ("email", "TEXT", 1, 0),
    ("email_key", "TEXT", 1, 0),
    ("company", "TEXT", 0, 0),
    ("external_id", "TEXT", 0, 0),
    ("created_at", "TEXT", 1, 0),
    ("updated_at", "TEXT", 1, 0),
)


class CustomerStorage:
    def __init__(self, db_path: Path) -> None:
        # Configuration/environment precedence belongs to the app factory.
        path = Path(db_path)
        self.db_path = path if path.is_absolute() else Path(__file__).resolve().parents[1] / path

    @contextmanager
    def _connection(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        connection = None
        try:
            connection = sqlite3.connect(self.db_path, timeout=5.0, isolation_level=None)
            connection.row_factory = sqlite3.Row
            if write:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            if write:
                connection.commit()
        except sqlite3.Error as exc:
            # Do not log SQL exception text: constraint/trigger messages can contain data.
            code = getattr(exc, "sqlite_errorcode", None)
            logger.error("SQLite operation failed (%s, code=%s)", type(exc).__name__, code)
            if code is not None and (code & 0xFF) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise StorageUnavailable("Customer storage temporarily unavailable") from exc
            raise StorageError("Customer storage operation failed") from exc
        except (ValidationError, ValueError, TypeError, OverflowError) as exc:
            logger.error("Stored customer conversion failed (%s)", type(exc).__name__)
            raise StorageError("Invalid stored customer data") from exc
        finally:
            if connection is not None:
                try:
                    if connection.in_transaction:
                        connection.rollback()
                finally:
                    connection.close()

    def initialise(self) -> None:
        """Create an empty schema, or validate it without migrating existing data."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with self._connection() as connection:
                connection.execute("BEGIN IMMEDIATE")
                objects = connection.execute(
                    "SELECT type, name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
                ).fetchall()
                if not objects:
                    connection.execute(_SCHEMA)
                self._validate_schema(connection)
                connection.commit()
                # journal_mode cannot be changed inside the schema transaction.
                mode = connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]
                if mode.lower() != "wal":
                    raise StorageError("WAL mode unavailable")
        except OSError as exc:
            logger.error("Database directory initialisation failed (%s)", type(exc).__name__)
            raise StorageError("Customer storage initialisation failed") from exc
        except StorageError:
            logger.error("Customer storage initialisation failed")
            raise

    @staticmethod
    def _validate_schema(connection: sqlite3.Connection) -> None:
        columns = connection.execute("PRAGMA table_xinfo(customers)").fetchall()
        actual = tuple((row["name"], row["type"].upper(), row["notnull"], row["pk"]) for row in columns)
        if actual != _COLUMNS or any(row["dflt_value"] is not None or row["hidden"] for row in columns):
            raise StorageError("Incompatible customer schema")
        # Conservative validation also rejects altered collations, CHECKs, foreign
        # keys, WITHOUT ROWID and triggers rather than silently changing behaviour.
        ddl = connection.execute(
            "SELECT sql FROM sqlite_schema WHERE type='table' AND name='customers'"
        ).fetchone()[0]
        normalise = lambda sql: "".join(sql.split()).rstrip(";").lower()
        if normalise(ddl) != normalise(_SCHEMA):
            raise StorageError("Incompatible customer schema")
        unique_columns = set()
        for index in connection.execute("PRAGMA index_list(customers)").fetchall():
            if not index["unique"]:
                continue
            # Identifier comes only from SQLite metadata; quote it as an identifier.
            name = index["name"].replace('"', '""')
            keys = [row for row in connection.execute(f'PRAGMA index_xinfo("{name}")') if row["key"]]
            if index["partial"] or len(keys) != 1 or keys[0]["coll"] != "BINARY":
                raise StorageError("Incompatible customer uniqueness constraints")
            unique_columns.add(keys[0]["name"])
        if unique_columns != {"id", "email_key", "external_id"}:
            raise StorageError("Incompatible customer uniqueness constraints")
        if connection.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='trigger' AND tbl_name='customers'"
        ).fetchone():
            raise StorageError("Incompatible customer triggers")

    @staticmethod
    def _customer(row: sqlite3.Row) -> Customer:
        data = dict(row)
        for field in ("created_at", "updated_at"):
            value = datetime.fromisoformat(data[field])
            if value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(value):
                raise ValueError("Stored timestamp must be UTC")
            data[field] = value
        return Customer(**data)

    def _get(self, connection: sqlite3.Connection, customer_id: UUID) -> Customer:
        row = connection.execute(
            f"SELECT {_FIELDS} FROM customers WHERE id = ?", (str(customer_id),)
        ).fetchone()
        if row is None:
            raise CustomerNotFound()
        return self._customer(row)

    @staticmethod
    def _check_email(connection: sqlite3.Connection, email: str, exclude_id: str = "") -> None:
        if connection.execute(
            "SELECT 1 FROM customers WHERE email_key = ? AND id != ?",
            (email.casefold(), exclude_id),
        ).fetchone():
            raise DuplicateEmail()

    @staticmethod
    def _check_external_id(
        connection: sqlite3.Connection, external_id: str | None, exclude_id: str = ""
    ) -> None:
        if external_id is not None and connection.execute(
            "SELECT 1 FROM customers WHERE external_id = ? COLLATE BINARY AND id != ?",
            (external_id, exclude_id),
        ).fetchone():
            raise DuplicateExternalID()

    def create_customer(self, payload: CustomerCreate) -> Customer:
        with self._connection(write=True) as connection:
            self._check_email(connection, payload.email)
            self._check_external_id(connection, payload.external_id)
            now = datetime.now(timezone.utc)
            customer = Customer(id=uuid4(), created_at=now, updated_at=now, **payload.model_dump())
            connection.execute(
                "INSERT INTO customers (id, name, email, email_key, company, external_id, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (str(customer.id), customer.name, customer.email, customer.email.casefold(),
                 customer.company, customer.external_id, now.isoformat(), now.isoformat()),
            )
            return self._get(connection, customer.id)

    def list_customers(self) -> list[Customer]:
        with self._connection() as connection:
            return [self._customer(row) for row in connection.execute(
                f"SELECT {_FIELDS} FROM customers ORDER BY sequence ASC"
            ).fetchall()]

    def get_customer(self, customer_id: UUID) -> Customer:
        with self._connection() as connection:
            return self._get(connection, customer_id)

    def _save_update(
        self, connection: sqlite3.Connection, customer: Customer, changes: dict
    ) -> Customer:
        updated = customer.model_copy(update={**changes, "updated_at": datetime.now(timezone.utc)})
        connection.execute(
            "UPDATE customers SET name = ?, email = ?, email_key = ?, company = ?, "
            "external_id = ?, updated_at = ? WHERE id = ?",
            (updated.name, updated.email, updated.email.casefold(), updated.company,
             updated.external_id, updated.updated_at.isoformat(), str(updated.id)),
        )
        return self._get(connection, updated.id)

    def update_customer(self, customer_id: UUID, payload: CustomerUpdate) -> Customer:
        with self._connection(write=True) as connection:
            customer = self._get(connection, customer_id)
            changes = payload.model_dump(exclude_unset=True)
            if "email" in changes:
                self._check_email(connection, changes["email"], str(customer_id))
            if "external_id" in changes:
                self._check_external_id(connection, changes["external_id"], str(customer_id))
            return self._save_update(connection, customer, changes)

    def update_erp_customer(self, external_id: str, payload: ERPCompanyUpdate) -> Customer:
        with self._connection(write=True) as connection:
            rows = connection.execute(
                f"SELECT {_FIELDS} FROM customers WHERE external_id = ? COLLATE BINARY LIMIT 2",
                (external_id,),
            ).fetchall()
            if not rows:
                raise CustomerNotFound()
            if len(rows) > 1:
                raise AmbiguousExternalID()
            return self._save_update(connection, self._customer(rows[0]), {"company": payload.company})
