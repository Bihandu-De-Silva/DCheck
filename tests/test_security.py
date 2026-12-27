"""Security tests (spec Section 14 and Section 18.4)."""

import hashlib
import sqlite3
import time
from pathlib import Path

import pytest

from conftest import make_db
from dcheck.database import Database, dedupe_names, is_identifier, q
from dcheck.errors import DatabaseOpenError, QueryTimeout


def sha256_file(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_sec_1_db_unchanged(tmp_path):
    db_path = make_db(
        tmp_path,
        {
            "t": (
                "CREATE TABLE t (x INTEGER)",
                [(1,), (2,)],
            )
        },
    )
    before = sha256_file(db_path)
    db = Database(db_path)
    try:
        assert db.conn.execute("SELECT count(*) FROM t").fetchone()[0] == 2
    finally:
        db.close()
    assert sha256_file(db_path) == before


def test_sec_1_missing_db_not_created(tmp_path):
    db_path = tmp_path / "missing.db"
    with pytest.raises(DatabaseOpenError) as excinfo:
        Database(str(db_path))
    assert str(excinfo.value) == f"database file not found: {db_path}"
    assert not db_path.exists()


def test_sec_1_wal_no_sidecars(tmp_path):
    db_path = tmp_path / "wal.db"
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE t (x INTEGER)")
        conn.execute("INSERT INTO t (x) VALUES (42)")
        conn.commit()
    finally:
        conn.close()

    assert sorted(p.name for p in tmp_path.iterdir()) == ["wal.db"]

    db = Database(str(db_path))
    try:
        assert db.conn.execute("SELECT x FROM t").fetchone()[0] == 42
    finally:
        db.close()

    assert sorted(p.name for p in tmp_path.iterdir()) == ["wal.db"]


BLOCKED_STATEMENTS = [
    "INSERT INTO t (x) VALUES (1)",
    "UPDATE t SET x = 2",
    "DELETE FROM t",
    "DROP TABLE t",
    "CREATE TABLE t2 (x INTEGER)",
    "ALTER TABLE t ADD COLUMN y INTEGER",
    "ATTACH DATABASE ':memory:' AS m",
    "DETACH DATABASE m",
    "REINDEX ix_x",
    "VACUUM",
    "PRAGMA writable_schema=ON",
    "BEGIN",
    "load_extension('x')",
    "SELECT load_extension('x')",
]


@pytest.fixture
def indexed_db(tmp_path):
    db_path = make_db(
        tmp_path,
        {
            "t": (
                "CREATE TABLE t (x INTEGER); CREATE INDEX ix_x ON t(x)",
                [(1,), (2,)],
            )
        },
    )
    db = Database(db_path)
    try:
        yield db
    finally:
        db.close()


@pytest.mark.parametrize("statement", BLOCKED_STATEMENTS)
def test_sec_2_writes_blocked_parametrized(indexed_db, statement):
    with pytest.raises(sqlite3.Error):
        indexed_db.conn.execute(statement)


def test_sec_2_select_and_recursive_work(indexed_db):
    assert indexed_db.conn.execute("SELECT 1").fetchone() == (1,)
    rows = indexed_db.conn.execute(
        "WITH RECURSIVE c(x) AS "
        "(SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 5) "
        "SELECT sum(x) FROM c"
    ).fetchone()
    assert rows == (15,)


def test_identifiers():
    for good in ["orders", "a", "_x", "A1_b", "x" * 128]:
        assert is_identifier(good)
        assert q(good) == f'"{good}"'

    for bad in [
        "",
        "1abc",
        "orders; DROP TABLE orders",
        "a b",
        'a"b',
        "a.b",
        "x" * 129,
        None,
        123,
    ]:
        assert not is_identifier(bad)

    for bad in ["orders; DROP TABLE orders", 'a"b', "a b"]:
        with pytest.raises(ValueError):
            q(bad)


def test_cannot_open_non_sqlite_file(tmp_path):
    bad = tmp_path / "not.db"
    bad.write_bytes(b"this is not a sqlite database at all")
    with pytest.raises(DatabaseOpenError) as excinfo:
        Database(str(bad))
    assert str(excinfo.value).startswith("cannot open database: ")


def test_directory_is_not_a_file(tmp_path):
    with pytest.raises(DatabaseOpenError) as excinfo:
        Database(str(tmp_path))
    assert str(excinfo.value) == f"database path is not a file: {tmp_path}"


@pytest.fixture
def schema_db(tmp_path):
    db_path = make_db(
        tmp_path,
        {
            "t": (
                "CREATE TABLE t (b INTEGER, a TEXT, c REAL); "
                "CREATE VIEW v AS SELECT b FROM t",
                [],
            ),
            "sqliteXusers": (
                "CREATE TABLE sqliteXusers (id INTEGER PRIMARY KEY AUTOINCREMENT)",
                [],
            ),
        },
    )
    db = Database(db_path)
    try:
        yield db
    finally:
        db.close()


def test_introspection_works_with_authorizer(schema_db):
    assert schema_db.list_tables() == ["sqliteXusers", "t", "v"]


def test_introspection_lists_views(schema_db):
    assert "v" in schema_db.list_tables()


def test_introspection_hides_sqlite_internal_tables(schema_db):
    tables = schema_db.list_tables()
    assert "sqlite_sequence" not in tables
    assert "sqliteXusers" in tables


def test_table_columns_in_table_order(schema_db):
    assert schema_db.table_columns("t") == ["b", "a", "c"]


def test_table_columns_unknown_table_returns_none(schema_db):
    assert schema_db.table_columns("missing") is None


def test_has_table_and_column_ignore_case(schema_db):
    assert schema_db.has_table("T")
    assert schema_db.has_table("sqlitexusers")
    assert schema_db.has_table("V")
    assert not schema_db.has_table("missing")
    assert schema_db.has_column("T", "B")
    assert schema_db.has_column("t", "c")
    assert not schema_db.has_column("t", "zzz")
    assert not schema_db.has_column("missing", "b")


def test_dedupe_names():
    assert dedupe_names(["a", "a"]) == ["a", "a_2"]
    assert dedupe_names(["a", "a", "a_2"]) == ["a", "a_2", "a_2_2"]
    assert dedupe_names(["a", "b", "c"]) == ["a", "b", "c"]
    assert dedupe_names([]) == []


def test_rows_scalar_and_stream(schema_db):
    assert schema_db.rows("SELECT 1 AS a, 2 AS a, 3 AS a_2") == [
        {"a": 1, "a_2": 2, "a_2_2": 3}
    ]
    assert schema_db.rows("SELECT 1 AS one WHERE 0") == []
    assert schema_db.scalar("SELECT 1 WHERE 0") is None
    assert schema_db.scalar("SELECT 7") == 7
    assert list(schema_db.stream("SELECT 1, 2")) == [(1, 2)]


def test_time_exceeded_outside_and_after_block(schema_db):
    assert schema_db.time_exceeded() is False
    with schema_db.time_limit(10):
        assert schema_db.time_exceeded() is False
    assert schema_db.time_exceeded() is False


def test_sec_6_timeout_database(schema_db):
    start = time.monotonic()
    with pytest.raises(QueryTimeout):
        with schema_db.time_limit(1):
            schema_db.scalar(
                "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL "
                "SELECT x + 1 FROM c) SELECT count(*) FROM c"
            )
    assert time.monotonic() - start < 3
    # After a timeout, the connection still works and the handler is cleared.
    assert schema_db.scalar("SELECT 1") == 1
    assert schema_db.time_exceeded() is False


def test_tiny_float_limit_raises_query_timeout(schema_db):
    with pytest.raises(QueryTimeout):
        with schema_db.time_limit(0.000001):
            schema_db.scalar(
                "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL "
                "SELECT x + 1 FROM c) SELECT count(*) FROM c"
            )
    assert schema_db.scalar("SELECT 1") == 1
