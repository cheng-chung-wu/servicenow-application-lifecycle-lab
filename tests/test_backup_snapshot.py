"""Isolated same-connection SQLite snapshot feasibility experiment."""

import json
from pathlib import Path
import subprocess
import sys
import time

import pytest


_EXPERIMENT = r'''
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import time

from fastapi.testclient import TestClient
from crm_api.main import create_app
from crm_api.storage import CustomerStorage

root = Path(sys.argv[1]).resolve()
source_path = root / "source.sqlite3"
destination_path = root / "snapshot.sqlite3"
assert all(path.parent == root for path in (source_path, destination_path))
report = {"python": sys.version, "sqlite": sqlite3.sqlite_version, "sqlite_error": None}
print(json.dumps({"phase": "setup", **report}), flush=True)

def rows(connection):
    return [dict(row) for row in connection.execute(
        "SELECT * FROM customers ORDER BY sequence ASC"
    ).fetchall()]

with TestClient(create_app(db_path=source_path)) as client:
    seeded = []
    for payload in (
        {"name": "Snapshot A", "email": "straße@example.com", "company": "Original", "external_id": "ERP-SNAPSHOT-001"},
        {"name": "Snapshot B", "email": "snapshot.b@example.com", "external_id": None},
    ):
        response = client.post("/customers", json=payload)
        assert response.status_code == 201
        seeded.append(response.json())

    with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True, isolation_level=None)) as connection_a:
        connection_a.row_factory = sqlite3.Row
        try:
            connection_a.execute("BEGIN")
            old_rows = rows(connection_a)
            assert len(old_rows) == 2
            assert connection_a.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
            assert [tuple(row) for row in connection_a.execute("PRAGMA integrity_check")] == [("ok",)]
            CustomerStorage._validate_schema(connection_a)
            assert connection_a.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 2

            response = client.post("/customers", json={
                "name": "New Snapshot Customer", "email": "snapshot.new@example.com", "external_id": "ERP-SNAPSHOT-NEW",
            })
            assert response.status_code == 201
            response = client.patch(f"/customers/{seeded[0]['id']}", json={"company": "Committed Update"})
            assert response.status_code == 200
            assert rows(connection_a) == old_rows
            with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as latest:
                latest.row_factory = sqlite3.Row
                new_rows = rows(latest)
            assert len(new_rows) == 3
            assert new_rows[0]["company"] == "Committed Update"
            assert new_rows != old_rows

            with destination_path.open("xb"):
                pass
            print(json.dumps({"phase": "backup_started", **report}), flush=True)
            started = time.monotonic()
            try:
                with closing(sqlite3.connect(destination_path.as_uri() + "?mode=rw", uri=True)) as destination:
                    connection_a.backup(destination)
            except sqlite3.Error as exc:
                report.update(result="sqlite_error", sqlite_error={
                    "type": type(exc).__name__, "message": str(exc),
                    "code": getattr(exc, "sqlite_errorcode", None),
                }, elapsed_seconds=time.monotonic() - started)
                print(json.dumps({"phase": "result", **report}), flush=True)
                raise
            report["elapsed_seconds"] = time.monotonic() - started
            assert connection_a.in_transaction
            assert rows(connection_a) == old_rows
            with closing(sqlite3.connect(destination_path.as_uri() + "?mode=ro", uri=True)) as copied:
                assert copied.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                copied.row_factory = sqlite3.Row
                CustomerStorage._validate_schema(copied)
                copied_rows = rows(copied)
            report["matches_old"] = copied_rows == old_rows
            report["matches_new"] = copied_rows == new_rows
            report["result"] = "old_snapshot" if report["matches_old"] else "latest_state" if report["matches_new"] else "other_state"
            print(json.dumps({"phase": "result", **report}), flush=True)
        finally:
            if connection_a.in_transaction:
                connection_a.rollback()

allowed = {path.name + suffix for path in (source_path, destination_path) for suffix in ("", "-wal", "-shm")}
assert all(path.is_file() and path.name in allowed for path in root.rglob("*"))
print(json.dumps({"phase": "cleanup_complete"}), flush=True)
'''


def test_backup_uses_same_connection_read_snapshot(tmp_path):
    """SNAPSHOT-001: observe first, then assert the proposed old-snapshot behaviour."""
    project_root = Path(__file__).resolve().parents[1]
    started = time.monotonic()
    process = subprocess.Popen(
        [sys.executable, "-B", "-c", _EXPERIMENT, str(tmp_path.resolve())],
        cwd=project_root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        try:
            stdout, stderr = process.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
            print(stdout)
            print(stderr)
            pytest.fail(
                f"SNAPSHOT-001 exceeded 20-second parent deadline; child killed and reaped; "
                f"elapsed={time.monotonic() - started:.3f}s"
            )
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()

    print(stdout)
    if stderr:
        print(stderr)
    assert process.returncode == 0, f"Experiment subprocess failed: {stderr}"
    observations = [json.loads(line) for line in stdout.splitlines()]
    result = next(item for item in observations if item["phase"] == "result")
    assert observations[-1]["phase"] == "cleanup_complete"
    assert result["sqlite_error"] is None
    assert result["result"] == "old_snapshot", f"Proposed snapshot assertion disproven: {result}"
    assert result["matches_old"] is True
    assert result["matches_new"] is False
