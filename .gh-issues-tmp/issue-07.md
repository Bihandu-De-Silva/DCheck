## Goal
Open a SQLite database so the tool can read it and can never change it, and add the identifier helpers.

## Spec
Sections 8.1, 8.2, 8.3, 14 (SEC-1, SEC-2), 18.4.

## Tasks
- [ ] Identifier helpers at module level in `src/dcheck/database.py`:
  - `IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")`, `is_identifier(name) -> bool` (False for non-strings), `q(name) -> str` (raises `ValueError` on a bad name; returns the name wrapped in double quotes).
- [ ] `class Database` in `src/dcheck/database.py`:
  - `__init__(self, path: str)`: follow Section 8.2 steps 1 to 4 exactly.
    1. Missing path -> `DatabaseOpenError(f"database file not found: {path}")`; not a file -> `DatabaseOpenError(f"database path is not a file: {path}")`.
    2. WAL check: read the first 20 bytes; bytes 18 and 19 equal to 2 mean WAL mode. URI = `p.resolve().as_uri() + "?mode=ro"`; append `"&immutable=1"` only when it is WAL mode AND the file `<db path>-wal` does not exist. Connect with `sqlite3.connect(uri, uri=True, timeout=5.0, isolation_level=None)`.
    3. Install the authorizer with `conn.set_authorizer(...)` (Section 8.3).
    4. Verify SQLite with `SELECT count(*) FROM sqlite_master`; on `sqlite3.Error` close and raise `DatabaseOpenError(f"cannot open database: {e}")`.
  - `conn` attribute (the `sqlite3.Connection`; only tests and `database.py` may use it, DB-9), `path` attribute, `close()` method.
  - Authorizer callback `(action, arg1, arg2, dbname, source) -> int`: allow `SQLITE_SELECT`, `SQLITE_READ`, `SQLITE_RECURSIVE`; allow `SQLITE_FUNCTION` unless `(arg2 or "").lower()` is in `{"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer"}`; allow `SQLITE_PRAGMA` only when `(arg1 or "").lower()` is `"table_info"` or `"table_xinfo"`; return `SQLITE_DENY` for everything else. Never raise (DB-6). If `sqlite3.SQLITE_RECURSIVE` is missing, raise `DatabaseOpenError("SQLite library is too old")`.
- [ ] Tests in `tests/test_security.py` (names start with `test_sec_`):
  - `test_sec_1_db_unchanged`: sha256 of the database file before and after opening, querying, closing.
  - `test_sec_1_missing_db_not_created`: `DatabaseOpenError`; the file still does not exist.
  - `test_sec_1_wal_no_sidecars`: create a WAL database (`PRAGMA journal_mode=WAL`, create a table, insert, close cleanly), assert the folder holds only the database file; open, read, close; assert the folder still holds only the database file.
  - `test_sec_2_writes_blocked_parametrized`: on a fixture database that has at least one index (`CREATE INDEX ix_x ON t(x)`), run each statement through `db.conn.execute(...)` and expect `sqlite3.Error`: `INSERT INTO ...`, `UPDATE ...`, `DELETE FROM ...`, `DROP TABLE ...`, `CREATE TABLE ...`, `ALTER TABLE ...`, `ATTACH DATABASE ':memory:' AS m`, `DETACH`, `REINDEX ix_x`, `VACUUM`, `PRAGMA writable_schema=ON`, `BEGIN`, `load_extension('x')`.
  - `test_sec_2_select_and_recursive_work`: `SELECT 1` and a `WITH RECURSIVE` query succeed.
  - `test_identifiers`: `is_identifier` and `q` accept and reject the examples in Section 8.1, including `orders; DROP TABLE orders` and names with a quote.

## Done when
- All tests above pass.
- Opening a missing file never creates it.

## Notes
A non-WAL file opened with `mode=ro` creates no sidecar files. Do not add a plain `PRAGMA busy_timeout` in setup; `timeout=5.0` handles it.