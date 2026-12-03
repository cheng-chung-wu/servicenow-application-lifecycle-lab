"""SQLite backup verification using isolated, API-created customer data."""

from contextlib import closing
import sqlite3

from fastapi.testclient import TestClient

from crm_api.main import create_app
from crm_api.models import Customer


def test_sqlite_backup_preserves_customer_records(tmp_path):
    """BACKUP-001: backup preserves the production schema and committed records."""
    source_path = tmp_path / "source.sqlite3"
    backup_path = tmp_path / "backup.sqlite3"
    assert source_path != backup_path
    for path in (source_path, backup_path):
        assert path.resolve().is_relative_to(tmp_path.resolve())

    app = create_app(db_path=source_path)
    with TestClient(app) as client:
        originals = []
        for payload in (
            {"name": "Customer A", "email": "straße@example.com", "company": "Original Company"},
            {"name": "Customer B", "email": "Customer.B@example.com", "external_id": "ERP-BACKUP-001"},
            {"name": "Customer C", "email": "customer.c@example.com", "external_id": None},
        ):
            response = client.post("/customers", json=payload)
            assert response.status_code == 201
            originals.append(response.json())
        response = client.patch(
            f"/customers/{originals[0]['id']}", json={"company": "Updated Company"},
        )
        assert response.status_code == 200
        originals[0] = response.json()
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert listed.json() == originals

    assert source_path.is_file()
    assert not backup_path.exists()
    # Reserve a fresh destination without truncating any existing file.
    with backup_path.open("xb"):
        pass
    with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup_path.as_uri() + "?mode=rw", uri=True)) as destination:
            source.backup(destination)

    with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup_path.as_uri() + "?mode=ro", uri=True)) as backup:
            for connection in (source, backup):
                assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]

            source_schema = source.execute(
                "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
            ).fetchall()
            assert backup.execute(
                "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
            ).fetchall() == source_schema

            expected_names = [
                "sequence", "id", "name", "email", "email_key", "company",
                "external_id", "created_at", "updated_at",
            ]
            source_columns = source.execute("PRAGMA table_info(customers)").fetchall()
            assert [column[1] for column in source_columns] == expected_names
            assert backup.execute("PRAGMA table_info(customers)").fetchall() == source_columns
            assert [(column[1], column[5]) for column in source_columns if column[5]] == [("sequence", 1)]

            for connection in (source, backup):
                unique_keys = set()
                for index in connection.execute("PRAGMA index_list(customers)").fetchall():
                    if not index[2]:
                        continue
                    assert index[4] == 0  # No partial uniqueness constraints.
                    quoted_name = index[1].replace('"', '""')
                    keys = [row for row in connection.execute(
                        f'PRAGMA index_xinfo("{quoted_name}")'
                    ).fetchall() if row[5]]
                    assert len(keys) == 1
                    assert keys[0][4] == "BINARY"
                    unique_keys.add(keys[0][2])
                assert unique_keys == {"id", "email_key", "external_id"}

            source.row_factory = sqlite3.Row
            backup.row_factory = sqlite3.Row
            source_rows = [dict(row) for row in source.execute(
                "SELECT * FROM customers ORDER BY sequence ASC"
            ).fetchall()]
            backup_rows = [dict(row) for row in backup.execute(
                "SELECT * FROM customers ORDER BY sequence ASC"
            ).fetchall()]
            assert backup_rows == source_rows
            assert len(backup_rows) == 3
            assert len({row["id"] for row in backup_rows}) == 3
            external_ids = [row["external_id"] for row in backup_rows if row["external_id"] is not None]
            assert len(external_ids) == len(set(external_ids))
            assert [row["external_id"] for row in backup_rows] == [None, "ERP-BACKUP-001", None]
            for row, original in zip(backup_rows, originals, strict=True):
                assert row["email_key"] == row["email"].casefold()
                customer = Customer(**{
                    key: value for key, value in row.items() if key not in {"sequence", "email_key"}
                })
                assert customer.model_dump(mode="json") == original

    # Only the two selected database families may be created in this test directory.
    assert {path.name for path in tmp_path.glob("*.sqlite3")} == {source_path.name, backup_path.name}
    allowed = {
        path.name + suffix
        for path in (source_path, backup_path)
        for suffix in ("", "-wal", "-shm")
    }
    assert all(path.is_file() and path.name in allowed for path in tmp_path.rglob("*"))


def test_backup_captures_committed_wal_records(tmp_path):
    """WAL-001: backup sees newer commits while another reader retains its snapshot."""
    source_path = tmp_path / "source.sqlite3"
    backup_path = tmp_path / "backup.sqlite3"
    assert source_path != backup_path
    assert all(path.resolve().is_relative_to(tmp_path.resolve()) for path in (source_path, backup_path))

    app = create_app(db_path=source_path)
    with TestClient(app) as client:
        response = client.post(
            "/customers",
            json={"name": "Initial Customer", "email": "initial.wal@example.com", "company": "Original Company"},
        )
        assert response.status_code == 201
        initial = response.json()

        reader = sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True, isolation_level=None)
        reader.row_factory = sqlite3.Row
        try:
            reader.execute("BEGIN")
            old_rows = [dict(row) for row in reader.execute(
                "SELECT * FROM customers ORDER BY sequence ASC"
            ).fetchall()]
            assert len(old_rows) == 1
            assert old_rows[0]["id"] == initial["id"]
            assert old_rows[0]["company"] == "Original Company"
            assert reader.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"

            response = client.post(
                "/customers",
                json={"name": "New WAL Customer", "email": "new.wal@example.com", "external_id": "ERP-WAL-001"},
            )
            assert response.status_code == 201
            added = response.json()
            response = client.patch(
                f"/customers/{initial['id']}", json={"company": "Committed WAL Company"},
            )
            assert response.status_code == 200
            patched = response.json()
            assert patched["id"] == initial["id"]
            assert patched["created_at"] == initial["created_at"]
            assert patched["company"] == "Committed WAL Company"
            listed = client.get("/customers")
            assert listed.status_code == 200
            committed = listed.json()
            assert committed == [patched, added]

            assert reader.in_transaction
            assert [dict(row) for row in reader.execute(
                "SELECT * FROM customers ORDER BY sequence ASC"
            ).fetchall()] == old_rows
            assert reader.execute("SELECT 1 FROM customers WHERE id = ?", (added["id"],)).fetchone() is None

            assert not backup_path.exists()
            with backup_path.open("xb"):
                pass
            with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
                source.row_factory = sqlite3.Row
                latest_rows = [dict(row) for row in source.execute(
                    "SELECT * FROM customers ORDER BY sequence ASC"
                ).fetchall()]
                source.row_factory = None
                schema = source.execute(
                    "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
                ).fetchall()
                with closing(sqlite3.connect(backup_path.as_uri() + "?mode=rw", uri=True)) as destination:
                    source.backup(destination)

            with closing(sqlite3.connect(backup_path.as_uri() + "?mode=ro", uri=True)) as backup:
                assert backup.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                assert backup.execute(
                    "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
                ).fetchall() == schema
                backup.row_factory = sqlite3.Row
                backup_rows = [dict(row) for row in backup.execute(
                    "SELECT * FROM customers ORDER BY sequence ASC"
                ).fetchall()]
                assert backup_rows == latest_rows
                assert backup_rows != old_rows
                assert len(backup_rows) == 2
                assert len({row["id"] for row in backup_rows}) == 2
                for row, expected in zip(backup_rows, committed, strict=True):
                    assert row["email_key"] == row["email"].casefold()
                    assert Customer(**{
                        key: value for key, value in row.items() if key not in {"sequence", "email_key"}
                    }).model_dump(mode="json") == expected
                assert backup_rows[0]["company"] == "Committed WAL Company"
                assert backup_rows[1]["id"] == added["id"]

            # Backup completed without ending or advancing the independent snapshot.
            assert reader.in_transaction
            assert [dict(row) for row in reader.execute(
                "SELECT * FROM customers ORDER BY sequence ASC"
            ).fetchall()] == old_rows
        finally:
            try:
                if reader.in_transaction:
                    reader.rollback()
            finally:
                reader.close()

    assert {path.name for path in tmp_path.glob("*.sqlite3")} == {source_path.name, backup_path.name}
    allowed = {
        path.name + suffix
        for path in (source_path, backup_path)
        for suffix in ("", "-wal", "-shm")
    }
    assert all(path.is_file() and path.name in allowed for path in tmp_path.rglob("*"))


def test_application_recovers_from_sqlite_backup(tmp_path):
    """RESTORE-001: a new database recovers the snapshot and accepts new writes."""
    source_path = tmp_path / "source.sqlite3"
    backup_path = tmp_path / "backup.sqlite3"
    restored_path = tmp_path / "restored.sqlite3"
    paths = (source_path, backup_path, restored_path)
    assert len(set(paths)) == 3
    assert all(path.resolve().is_relative_to(tmp_path.resolve()) for path in paths)

    # Test-local inspection only; never creates or repairs a schema.
    def snapshot(connection):
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        schema = connection.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
        ).fetchall()
        columns = connection.execute("PRAGMA table_info(customers)").fetchall()
        assert [column[1] for column in columns] == [
            "sequence", "id", "name", "email", "email_key", "company",
            "external_id", "created_at", "updated_at",
        ]
        assert [(column[1], column[5]) for column in columns if column[5]] == [("sequence", 1)]
        indexes = {}
        unique_keys = set()
        for index in connection.execute("PRAGMA index_list(customers)").fetchall():
            name = index[1].replace('"', '""')
            details = connection.execute(f'PRAGMA index_xinfo("{name}")').fetchall()
            indexes[index[1]] = (index, details)
            if index[2]:
                assert index[4] == 0
                keys = [row for row in details if row[5]]
                assert len(keys) == 1
                assert keys[0][4] == "BINARY"
                unique_keys.add(keys[0][2])
        assert unique_keys == {"id", "email_key", "external_id"}
        rows = connection.execute("SELECT * FROM customers ORDER BY sequence ASC").fetchall()
        return schema, columns, indexes, rows

    source_app = create_app(db_path=source_path)
    with TestClient(source_app) as client:
        originals = []
        for payload in (
            {"name": "Customer A", "email": "straße@example.com", "company": "Original Company"},
            {"name": "Customer B", "email": "Customer.B@example.com", "external_id": "ERP-RESTORE-001"},
            {"name": "Customer C", "email": "customer.c@example.com", "external_id": None},
        ):
            response = client.post("/customers", json=payload)
            assert response.status_code == 201
            originals.append(response.json())
        response = client.patch(
            f"/customers/{originals[0]['id']}", json={"company": "Updated Company"},
        )
        assert response.status_code == 200
        originals[0] = response.json()
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert listed.json() == originals

    assert source_path.is_file()
    assert not backup_path.exists()
    with backup_path.open("xb"):
        pass
    with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup_path.as_uri() + "?mode=rw", uri=True)) as destination:
            source.backup(destination)

    with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup_path.as_uri() + "?mode=ro", uri=True)) as backup:
            source_snapshot = snapshot(source)
            backup_snapshot = snapshot(backup)
            assert backup_snapshot == source_snapshot
            for row, original in zip(backup_snapshot[3], originals, strict=True):
                data = dict(zip([column[1] for column in backup_snapshot[1]], row, strict=True))
                assert data["email_key"] == data["email"].casefold()
                assert Customer(**{
                    key: value for key, value in data.items() if key not in {"sequence", "email_key"}
                }).model_dump(mode="json") == original

    assert not restored_path.exists()
    with restored_path.open("xb"):
        pass
    with closing(sqlite3.connect(backup_path.as_uri() + "?mode=ro", uri=True)) as backup:
        with closing(sqlite3.connect(restored_path.as_uri() + "?mode=rw", uri=True)) as destination:
            backup.backup(destination)

    # Offline validation precedes any restored application startup.
    with closing(sqlite3.connect(restored_path.as_uri() + "?mode=ro", uri=True)) as restored:
        assert snapshot(restored) == backup_snapshot

    restored_app = create_app(db_path=restored_path)
    with TestClient(restored_app) as client:
        for original in originals:
            response = client.get(f"/customers/{original['id']}")
            assert response.status_code == 200
            retrieved = response.json()
            assert retrieved == original
            for field in ("id", "external_id", "created_at", "updated_at"):
                assert retrieved[field] == original[field]
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == len(originals)
        original_ids = {record["id"] for record in originals}
        assert {record["id"] for record in listed.json()} == original_ids

        response = client.post(
            "/customers",
            json={"name": "New Customer", "email": "new.restore@example.com", "external_id": "ERP-RESTORE-NEW"},
        )
        assert response.status_code == 201
        new_customer = response.json()
        assert new_customer["id"] not in original_ids
        listed = client.get("/customers")
        assert listed.status_code == 200
        assert len(listed.json()) == len(originals) + 1
        assert {record["id"] for record in listed.json()} == original_ids | {new_customer["id"]}
        for original in originals:
            response = client.get(f"/customers/{original['id']}")
            assert response.status_code == 200
            assert response.json() == original

    # Recovery writes must not alter the original source or verified backup.
    for path in (source_path, backup_path):
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
            assert snapshot(connection) == backup_snapshot
    assert {path.name for path in tmp_path.glob("*.sqlite3")} == {path.name for path in paths}
    allowed = {path.name + suffix for path in paths for suffix in ("", "-wal", "-shm")}
    assert all(path.is_file() and path.name in allowed for path in tmp_path.rglob("*"))
