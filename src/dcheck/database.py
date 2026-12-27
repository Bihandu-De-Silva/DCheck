"""SQLite access layer: identifiers, read-only connection, authorizer."""

import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .errors import DatabaseOpenError, QueryTimeout

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")

_DENIED_FUNCTIONS = frozenset(
    {"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer"}
)
_ALLOWED_PRAGMAS = frozenset({"table_info", "table_xinfo"})


def is_identifier(name: object) -> bool:
    """Return True when name is a valid table or column identifier."""
    if not isinstance(name, str):
        return False
    return IDENTIFIER_RE.fullmatch(name) is not None


def q(name: str) -> str:
    """Quote a validated identifier with double quotes."""
    if not is_identifier(name):
        raise ValueError(f"invalid identifier: {name!r}")
    return '"' + name + '"'


def dedupe_names(names: list[str]) -> list[str]:
    """Keep the first name; rename later duplicates with _2, _3, ..."""
    result: list[str] = []
    used: set[str] = set()
    for name in names:
        candidate = name
        suffix = 2
        while candidate in used:
            candidate = f"{name}_{suffix}"
            suffix += 1
        used.add(candidate)
        result.append(candidate)
    return result


def _authorizer(action, arg1, arg2, dbname, source) -> int:
    """Deny-by-default SQLite authorizer callback (spec Section 8.3)."""
    try:
        if action in (
            sqlite3.SQLITE_SELECT,
            sqlite3.SQLITE_READ,
            sqlite3.SQLITE_RECURSIVE,
        ):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION:
            function_name = (arg2 or "").lower() if isinstance(arg2, str) else ""
            if function_name in _DENIED_FUNCTIONS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_PRAGMA:
            pragma_name = (arg1 or "").lower() if isinstance(arg1, str) else ""
            if pragma_name in _ALLOWED_PRAGMAS:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_DENY
    except Exception:
        return sqlite3.SQLITE_DENY


class Database:
    """Read-only SQLite database handle."""

    def __init__(self, path: str) -> None:
        p = Path(path)
        if not p.exists():
            raise DatabaseOpenError(f"database file not found: {path}")
        if not p.is_file():
            raise DatabaseOpenError(f"database path is not a file: {path}")

        if not hasattr(sqlite3, "SQLITE_RECURSIVE"):
            raise DatabaseOpenError("SQLite library is too old")

        is_wal = False
        try:
            with p.open("rb") as handle:
                header = handle.read(20)
        except OSError as exc:
            raise DatabaseOpenError(f"cannot open database: {exc}") from exc
        if len(header) >= 20 and header[18] == 0x02 and header[19] == 0x02:
            is_wal = True

        uri = p.resolve().as_uri() + "?mode=ro"
        if is_wal and not Path(f"{p}-wal").exists():
            uri += "&immutable=1"

        try:
            conn = sqlite3.connect(
                uri, uri=True, timeout=5.0, isolation_level=None
            )
        except sqlite3.Error as exc:
            raise DatabaseOpenError(f"cannot open database: {exc}") from exc

        self.path = path
        self.conn = conn
        self._deadline: float | None = None
        conn.set_authorizer(_authorizer)

        try:
            conn.execute("SELECT count(*) FROM sqlite_master")
        except sqlite3.Error as exc:
            conn.close()
            raise DatabaseOpenError(f"cannot open database: {exc}") from exc

    def close(self) -> None:
        """Close the database connection."""
        self.conn.close()

    def list_tables(self) -> list[str]:
        """Return table and view names in main, without sqlite_ internals."""
        cursor = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view') "
            "ORDER BY name"
        )
        return [
            name
            for (name,) in cursor.fetchall()
            if not name.startswith("sqlite_")
        ]

    def table_columns(self, table: str) -> list[str] | None:
        """Return column names in table order, or None when not found."""
        cursor = self.conn.execute(
            "SELECT name FROM pragma_table_info(?)", (table,)
        )
        columns = [name for (name,) in cursor.fetchall()]
        return columns or None

    def has_table(self, name: str) -> bool:
        """Case-insensitive check for a table or view."""
        lowered = name.lower()
        return any(table.lower() == lowered for table in self.list_tables())

    def has_column(self, table: str, column: str) -> bool:
        """Case-insensitive column check; False when the table is missing."""
        columns = self.table_columns(table)
        if columns is None:
            return False
        lowered = column.lower()
        return any(existing.lower() == lowered for existing in columns)

    @contextmanager
    def time_limit(self, seconds: float) -> Iterator[None]:
        """Install a progress handler that interrupts work after seconds."""
        deadline = time.monotonic() + seconds
        self._deadline = deadline

        def handler() -> int:
            return 1 if time.monotonic() >= deadline else 0

        self.conn.set_progress_handler(handler, 1000)
        try:
            yield
        finally:
            self.conn.set_progress_handler(None, 0)
            self._deadline = None

    def time_exceeded(self) -> bool:
        """True only while a deadline is active and has passed."""
        if self._deadline is None:
            return False
        return time.monotonic() >= self._deadline

    def _map_timeout(self, exc: sqlite3.OperationalError) -> None:
        if str(exc) == "interrupted" and self.time_exceeded():
            raise QueryTimeout("query timed out") from exc

    def scalar(self, sql: str, params: Any = ()) -> Any:
        """Return the first column of the first row, or None when no row."""
        try:
            row = self.conn.execute(sql, params).fetchone()
        except sqlite3.OperationalError as exc:
            self._map_timeout(exc)
            raise
        if row is None:
            return None
        return row[0]

    def rows(self, sql: str, params: Any = ()) -> list[dict[str, Any]]:
        """Run a query and return rows as dicts with deduplicated keys."""
        try:
            cursor = self.conn.execute(sql, params)
            raw_rows = cursor.fetchall()
        except sqlite3.OperationalError as exc:
            self._map_timeout(exc)
            raise
        names = dedupe_names([d[0] for d in (cursor.description or [])])
        return [dict(zip(names, row)) for row in raw_rows]

    def stream(self, sql: str, params: Any = ()) -> Iterator[tuple]:
        """Return an iterator over rows, mapping interruptions to QueryTimeout."""
        try:
            cursor = self.conn.execute(sql, params)
        except sqlite3.OperationalError as exc:
            self._map_timeout(exc)
            raise

        def _iterate() -> Iterator[tuple]:
            try:
                for row in cursor:
                    yield row
            except sqlite3.OperationalError as exc:
                self._map_timeout(exc)
                raise
            finally:
                cursor.close()

        return _iterate()
