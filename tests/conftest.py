"""Shared test helpers for dcheck (spec Section 18.1)."""

import os
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Sequence

import click.testing

from dcheck.cli import main
from dcheck.models import CheckResult, RunReport


def make_db(
    tmp_path: Path,
    tables: dict[str, tuple[str, Sequence[Sequence[Any]]]],
) -> str:
    """Create a SQLite file in tmp_path and return its path as a string.

    tables maps a table name to (create_sql, rows). create_sql may hold several
    statements (for example a CREATE TABLE and a CREATE INDEX). Each row must
    give one value per table column, in table order. The file is always
    tmp_path/test.db; pass a subfolder of tmp_path for a second database.
    """
    db_path = Path(tmp_path) / "test.db"
    conn = sqlite3.connect(str(db_path))
    try:
        for table_name, (create_sql, rows) in tables.items():
            conn.executescript(create_sql)
            row_list = [tuple(row) for row in rows]
            if row_list:
                placeholders = ", ".join("?" for _ in row_list[0])
                sql = f'INSERT INTO "{table_name}" VALUES ({placeholders})'
                conn.executemany(sql, row_list)
        conn.commit()
    finally:
        conn.close()
    return str(db_path)


def write_rules(tmp_path: Path, text: str, name: str = "dcheck.toml") -> str:
    """Write rules TOML text to a file in tmp_path and return its path."""
    path = Path(tmp_path) / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def run_cli(
    args: Sequence[str], cwd: str | Path | None = None
) -> tuple[int, str, str]:
    """Run the dcheck CLI in-process and return (exit_code, stdout, stderr)."""
    try:
        runner = click.testing.CliRunner(mix_stderr=False)
    except TypeError:
        # click 8.2 and newer capture stdout and stderr separately by default.
        runner = click.testing.CliRunner()
    old_cwd = os.getcwd()
    try:
        if cwd is not None:
            os.chdir(cwd)
        result = runner.invoke(main, list(args))
    finally:
        os.chdir(old_cwd)
    return result.exit_code, result.stdout, result.stderr


def build_report(
    results: Iterable[CheckResult] | None = None, **overrides: Any
) -> RunReport:
    """Build a RunReport by hand; overrides replaces any RunReport field."""
    fields: dict[str, Any] = {
        "database": "shop.db",
        "rules_file": "dcheck.toml",
        "started_at": "2026-12-27T09:00:00Z",
        "duration_ms": 10,
        "results": list(results or []),
    }
    fields.update(overrides)
    return RunReport(**fields)
