"""Security tests (spec Section 14 and Section 18.4)."""

import hashlib
import json
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import pytest

from conftest import make_db, run_cli, write_rules
from dcheck.config import load_rules_file
from dcheck.database import Database, dedupe_names, is_identifier, q
from dcheck.engine import run_checks
from dcheck.errors import ConfigError, DatabaseOpenError, QueryTimeout
from dcheck.models import CheckDef, RunContext
from dcheck.report import clean_message
from dcheck.rules import RULES, Rule, get_rule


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


def test_sec_3_value_binding(tmp_path):
    tricky = "x') OR 1=1 --"
    db_path = make_db(
        tmp_path,
        {"t": ("CREATE TABLE t (s TEXT)", [(tricky,), ("other",)])},
    )
    rules_text = """schema_version = 1

[[checks]]
name = "av"
type = "accepted_values"
table = "t"
column = "s"
values = ["x') OR 1=1 --"]
"""
    rules = write_rules(tmp_path, rules_text)
    before = sha256_file(db_path)
    config = load_rules_file(rules)
    db = Database(db_path)
    try:
        report = run_checks(
            config,
            db,
            database=db_path,
            rules_file=rules,
            today="2026-12-27",
        )
    finally:
        db.close()
    result = report.results[0]
    assert result.status == "fail"
    assert result.failures == 1
    assert result.samples == [{"s": "other"}]
    assert result.message == "1 row not in the accepted list"
    assert sha256_file(db_path) == before


def test_sec_3_identifier_rejected(tmp_path):
    rules_text = """schema_version = 1

[[checks]]
name = "bad"
type = "not_null"
table = "orders; DROP TABLE orders"
column = "id"
"""
    rules = write_rules(tmp_path, rules_text)
    with pytest.raises(ConfigError) as excinfo:
        load_rules_file(rules)
    assert all(
        message.startswith('check #1 ("bad"): ')
        for message in excinfo.value.messages
    )
    assert any(
        "'table' must be a valid identifier" in message
        for message in excinfo.value.messages
    )


def test_sec_4_forbidden_imports():
    root = Path(__file__).resolve().parents[1] / "src" / "dcheck"
    files = sorted(root.rglob("*.py"))
    assert files
    forbidden = [
        "eval(",
        "exec(",
        "pickle",
        "importlib",
        "subprocess",
        "os.system",
        "socket",
        "urllib",
        "http.client",
        "requests",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in text, f"{token!r} found in {path}"


def test_sec_5_no_network(monkeypatch, tmp_path):
    root = Path(__file__).resolve().parents[1]
    seed = tmp_path / "seed.py"
    shutil.copyfile(root / "examples" / "seed.py", seed)
    proc = subprocess.run(
        [sys.executable, str(seed)],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    db_path = str(tmp_path / "shop.db")
    assert (tmp_path / "shop.db").exists()

    triggered = []

    def blocked(*args, **kwargs):
        triggered.append(args)
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)

    rules = str(root / "examples" / "dcheck.toml")
    code, out, err = run_cli(
        ["run", "--db", db_path, "--rules", rules, "--format", "json"]
    )
    assert code == 1
    assert triggered == []
    assert "Traceback" not in err
    obj = json.loads(out)
    assert obj["summary"] == {
        "total": 11,
        "passed": 4,
        "failed": 6,
        "warnings": 1,
        "errors": 0,
    }


def test_sec_6_timeout_custom_sql(tmp_path):
    rules_text = """schema_version = 1

[[checks]]
name = "slow"
type = "custom_sql"
timeout_seconds = 1
sql = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT count(*) FROM c"
"""
    db_path = make_db(
        tmp_path, {"t": ("CREATE TABLE t (x INTEGER)", [(1,)])}
    )
    rules = write_rules(tmp_path, rules_text)
    config = load_rules_file(rules)
    db = Database(db_path)
    try:
        start = time.monotonic()
        report = run_checks(
            config,
            db,
            database=db_path,
            rules_file=rules,
            today="2026-12-27",
        )
        elapsed = time.monotonic() - start
    finally:
        db.close()
    result = report.results[0]
    assert result.status == "error"
    assert result.error_kind == "timeout"
    assert result.failures is None
    assert result.samples == []
    assert result.message == "check timed out after 1s"
    assert elapsed < 3


def test_sec_6_timeout_regex(tmp_path):
    db_path = make_db(
        tmp_path,
        {"t": ("CREATE TABLE t (s TEXT)", [("abc",), ("def",)])},
    )
    db = Database(db_path)
    try:
        check = CheckDef(
            index=1,
            name="rx",
            type="regex_match",
            severity="error",
            description="",
            timeout_seconds=1,
            table="t",
            params={
                "column": "s",
                "pattern": "[a-z]+",
                "mode": "full",
                "allow_null": True,
            },
        )
        ctx = RunContext(today="2026-12-27", sample_limit=3)
        with pytest.raises(QueryTimeout):
            with db.time_limit(0.000001):
                # Let the tiny deadline pass even on coarse clocks (Windows).
                time.sleep(0.05)
                get_rule("regex_match")().run(db, check, ctx)
    finally:
        db.close()


def test_sec_2_custom_sql_write_is_error_status(tmp_path):
    bad_rules = """schema_version = 1

[[checks]]
name = "insert_attempt"
type = "custom_sql"
sql = "INSERT INTO orders (id) VALUES (1)"
"""
    with pytest.raises(ConfigError) as excinfo:
        load_rules_file(write_rules(tmp_path, bad_rules, name="bad.toml"))
    assert any(
        "'sql' must start with SELECT or WITH" in message
        for message in excinfo.value.messages
    )

    db_path = make_db(
        tmp_path,
        {
            "orders": (
                "CREATE TABLE orders (id INTEGER)",
                [(1,), (2,)],
            )
        },
    )
    before = sha256_file(db_path)
    rules_text = """schema_version = 1

[[checks]]
name = "write_attempt"
type = "custom_sql"
sql = "SELECT 1; DROP TABLE orders"
"""
    rules = write_rules(tmp_path, rules_text, name="write.toml")
    code, out, err = run_cli(
        ["run", "--db", db_path, "--rules", rules, "--format", "json"]
    )
    assert code == 2
    assert sha256_file(db_path) == before
    obj = json.loads(out)
    result = obj["checks"][0]
    assert result["status"] == "error"
    assert result["error_kind"] == "invalid_sql"
    assert result["message"].startswith("invalid SQL: ")
    assert result["failures"] is None
    assert result["samples"] == []


def _simple_rules(settings="", check_body=None):
    body = "schema_version = 1\n"
    if settings:
        body += f"\n[settings]\n{settings}\n"
    if check_body is None:
        check_body = 'name = "c"\ntype = "not_null"\ntable = "t"\ncolumn = "x"'
    body += f"\n[[checks]]\n{check_body}\n"
    return body


def _expect_invalid(tmp_path, body, expected):
    path = write_rules(tmp_path, body, name="case.toml")
    with pytest.raises(ConfigError) as excinfo:
        load_rules_file(path)
    assert any(
        message == expected or message.endswith(expected)
        for message in excinfo.value.messages
    )


def test_sec_7_limits(tmp_path):
    # sample_limit: 0..20
    for value in (0, 20):
        path = write_rules(
            tmp_path,
            _simple_rules(settings=f"sample_limit = {value}"),
            name="ok.toml",
        )
        assert load_rules_file(path).settings.sample_limit == value
    for value in (-1, 21):
        _expect_invalid(
            tmp_path,
            _simple_rules(settings=f"sample_limit = {value}"),
            f"settings.sample_limit: must be an integer between 0 and 20 "
            f"(got {value})",
        )

    # max_value_length: 10..200
    for value in (10, 200):
        path = write_rules(
            tmp_path,
            _simple_rules(settings=f"max_value_length = {value}"),
            name="ok.toml",
        )
        assert load_rules_file(path).settings.max_value_length == value
    for value in (9, 201):
        _expect_invalid(
            tmp_path,
            _simple_rules(settings=f"max_value_length = {value}"),
            f"settings.max_value_length: must be an integer between 10 and 200 "
            f"(got {value})",
        )

    # accepted_values values: 1..500 items
    for count in (1, 500):
        values = ", ".join('"a"' for _ in range(count))
        body = _simple_rules(
            check_body='name = "c"\ntype = "accepted_values"\ntable = "t"\n'
            f'column = "x"\nvalues = [{values}]'
        )
        path = write_rules(tmp_path, body, name="ok.toml")
        assert len(load_rules_file(path).checks[0].params["values"]) == count
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "accepted_values"\ntable = "t"\n'
            'column = "x"\nvalues = []'
        ),
        "'values' must contain at least one item",
    )
    too_many = ", ".join('"a"' for _ in range(501))
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "accepted_values"\ntable = "t"\n'
            f'column = "x"\nvalues = [{too_many}]'
        ),
        "'values' must contain at most 500 items",
    )

    # regex_match pattern: 1..500 characters
    for length in (1, 500):
        body = _simple_rules(
            check_body='name = "c"\ntype = "regex_match"\ntable = "t"\n'
            f'column = "x"\npattern = "{"a" * length}"'
        )
        path = write_rules(tmp_path, body, name="ok.toml")
        assert len(load_rules_file(path).checks[0].params["pattern"]) == length
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "regex_match"\ntable = "t"\n'
            'column = "x"\npattern = ""'
        ),
        "'pattern' must not be empty",
    )
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "regex_match"\ntable = "t"\n'
            f'column = "x"\npattern = "{"a" * 501}"'
        ),
        "'pattern' must be at most 500 characters",
    )

    # custom_sql sql: 1..10000 characters after normalization
    exact = "SELECT " + "1" * 9993
    assert len(exact) == 10000
    path = write_rules(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "custom_sql"\n'
            f'sql = "{exact}"'
        ),
        name="ok.toml",
    )
    assert len(load_rules_file(path).checks[0].params["sql"]) == 10000
    _expect_invalid(
        tmp_path,
        _simple_rules(check_body='name = "c"\ntype = "custom_sql"\nsql = ""'),
        "'sql' must not be empty",
    )
    too_long = exact + "1"
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "custom_sql"\n'
            f'sql = "{too_long}"'
        ),
        "'sql' must be at most 10000 characters",
    )

    # unique columns: 2..10 items
    for count in (2, 10):
        cols = ", ".join(f'"c{i}"' for i in range(count))
        body = _simple_rules(
            check_body='name = "c"\ntype = "unique"\ntable = "t"\n'
            f"columns = [{cols}]"
        )
        path = write_rules(tmp_path, body, name="ok.toml")
        assert len(load_rules_file(path).checks[0].params["columns"]) == count
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "unique"\ntable = "t"\n'
            'columns = ["c1"]'
        ),
        "'columns' must contain at least 2 items",
    )
    eleven = ", ".join(f'"c{i}"' for i in range(11))
    _expect_invalid(
        tmp_path,
        _simple_rules(
            check_body='name = "c"\ntype = "unique"\ntable = "t"\n'
            f"columns = [{eleven}]"
        ),
        "'columns' must contain at most 10 items",
    )

    # messages are capped at 500 characters
    capped = clean_message("a" * 600)
    assert len(capped) == 500
    assert capped.endswith("...")


def test_sec_8_control_chars_escaped(tmp_path):
    db_path = make_db(
        tmp_path,
        {"t": ("CREATE TABLE t (v TEXT)", [("\x1b[31m\x07",)])},
    )
    rules_text = """schema_version = 1

[[checks]]
name = "ctl"
type = "accepted_values"
table = "t"
column = "v"
values = ["ok"]
"""
    rules = write_rules(tmp_path, rules_text)

    code, out, err = run_cli(["run", "--db", db_path, "--rules", rules])
    assert code == 1
    assert out.isascii()
    assert "\x1b" not in out
    assert "\x07" not in out
    assert "\\x1B[31m" in out
    assert "\\x07" in out

    code, out, err = run_cli(
        ["run", "--db", db_path, "--rules", rules, "--format", "json"]
    )
    assert code == 1
    assert out.isascii()
    assert "\x1b" not in out
    assert "\x07" not in out
    obj = json.loads(out)
    assert obj["checks"][0]["samples"][0]["v"] == "\\x1B[31m\\x07"


def test_sec_9_only_requested_file_written(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    db_path = make_db(
        work, {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])}
    )
    rules_text = """schema_version = 1

[[checks]]
name = "id_not_null"
type = "not_null"
table = "t"
column = "id"
"""
    rules = write_rules(work, rules_text)
    before = sorted(p.name for p in work.iterdir())

    code, out, err = run_cli(["run", "--db", db_path, "--rules", rules])
    assert code == 0
    assert sorted(p.name for p in work.iterdir()) == before

    report_path = work / "report.json"
    code, out, err = run_cli(
        [
            "run",
            "--db",
            db_path,
            "--rules",
            rules,
            "--format",
            "json",
            "--output",
            str(report_path),
        ]
    )
    assert code == 0
    after = sorted(p.name for p in work.iterdir())
    assert set(after) - set(before) == {"report.json"}
    assert set(before) - set(after) == set()


def test_sec_10_minimal_dependencies():
    root = Path(__file__).resolve().parents[1]
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dependencies"] == ["click>=8.1,<9"]


def test_sec_11_init_does_not_touch_other_files(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    keep = work / "keep.txt"
    keep.write_text("keep me", encoding="utf-8")
    other = work / "other.toml"
    other.write_text("schema_version = 1\n", encoding="utf-8")
    before = {p.name: p.read_bytes() for p in work.iterdir()}

    target = work / "dcheck.toml"
    code, out, err = run_cli(["init", "--path", str(target)])
    assert code == 0
    assert err == ""
    assert out == f"Created {target}\n"
    assert target.exists()
    assert keep.read_text(encoding="utf-8") == "keep me"
    assert other.read_text(encoding="utf-8") == "schema_version = 1\n"
    after = {p.name: p.read_bytes() for p in work.iterdir()}
    assert set(after) - set(before) == {"dcheck.toml"}
    for name, data in before.items():
        assert after[name] == data


def test_sec_12_no_traceback(monkeypatch, tmp_path):
    class BoomRule(Rule):
        type = "boom_rule"
        summary = "Boom."
        fields = frozenset()

        @classmethod
        def validate(cls, raw):
            return {}

        def run(self, db, check, ctx):
            raise RuntimeError("boom")

    monkeypatch.setitem(RULES, "boom_rule", BoomRule)
    db_path = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])}
    )
    rules_text = """schema_version = 1

[[checks]]
name = "boom"
type = "boom_rule"
table = "t"

[[checks]]
name = "ok"
type = "not_null"
table = "t"
column = "id"
"""
    rules = write_rules(tmp_path, rules_text)
    code, out, err = run_cli(
        ["run", "--db", db_path, "--rules", rules, "--format", "json"]
    )
    assert code == 2
    assert "Traceback" not in err
    assert "Traceback" not in out
    obj = json.loads(out)
    boom, ok = obj["checks"]
    assert boom["status"] == "error"
    assert boom["error_kind"] == "internal_error"
    assert boom["message"].startswith("internal error: RuntimeError: boom")
    assert ok["status"] == "pass"
