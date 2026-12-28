"""Check runner engine (spec Section 11)."""

import sqlite3
import time
from datetime import datetime, timezone
from typing import Any

from .database import Database
from .errors import QueryTimeout
from .models import (
    CheckDef,
    CheckResult,
    RulesConfig,
    RunContext,
    RunReport,
    Settings,
)
from .report import clean_message, sanitize_samples
from .rules import get_rule


def effective_timeout(
    check: CheckDef, timeout: int | None, settings: Settings
) -> int:
    """Check timeout wins over the CLI value, which wins over settings."""
    if check.timeout_seconds is not None:
        return check.timeout_seconds
    if timeout is not None:
        return timeout
    return settings.timeout_seconds


def _preflight(
    db: Database,
    targets: list[tuple[str, str | None]],
    tables_cache: list[set[str] | None],
    columns_cache: dict[str, set[str]],
) -> tuple[str, str] | None:
    """Check target tables and columns; return (error_kind, message) or None."""
    for table, column in targets:
        if tables_cache[0] is None:
            tables_cache[0] = {name.lower() for name in db.list_tables()}
        if table.lower() not in tables_cache[0]:
            return (
                "missing_table",
                f'table "{table}" not found in database',
            )
        if column is not None:
            key = table.lower()
            columns = columns_cache.get(key)
            if columns is None:
                columns = {
                    name.lower() for name in (db.table_columns(table) or [])
                }
                columns_cache[key] = columns
            if column.lower() not in columns:
                return (
                    "missing_column",
                    f'column "{column}" not found in table "{table}"',
                )
    return None


def run_checks(
    config: RulesConfig,
    db: Database,
    *,
    database: str,
    rules_file: str,
    samples: int | None = None,
    timeout: int | None = None,
    today: str | None = None,
) -> RunReport:
    """Run every check in file order and return the run report."""
    now = datetime.now(timezone.utc)
    started_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    if today is None:
        today = now.date().isoformat()

    sample_limit = (
        samples if samples is not None else config.settings.sample_limit
    )
    ctx = RunContext(today=today, sample_limit=sample_limit)
    max_value_length = config.settings.max_value_length

    run_start = time.perf_counter()
    results: list[CheckResult] = []
    tables_cache: list[set[str] | None] = [None]
    columns_cache: dict[str, set[str]] = {}

    for check in config.checks:
        check_start = time.perf_counter()
        rule_cls = get_rule(check.type)
        limit = effective_timeout(check, timeout, config.settings)

        status = "error"
        failures: int | None = None
        message = ""
        samples_out: list[dict[str, Any]] = []
        error_kind: str | None = None

        problem = _preflight(
            db, rule_cls.targets(check), tables_cache, columns_cache
        )
        if problem is not None:
            error_kind, message = problem
        else:
            try:
                with db.time_limit(limit):
                    outcome = rule_cls().run(db, check, ctx)
            except QueryTimeout:
                error_kind = "timeout"
                message = f"check timed out after {limit}s"
            except sqlite3.Error as exc:
                if check.type == "custom_sql":
                    error_kind = "invalid_sql"
                    message = clean_message(f"invalid SQL: {exc}")
                else:
                    error_kind = "db_error"
                    message = clean_message(f"database error: {exc}")
            except Exception as exc:
                error_kind = "internal_error"
                message = clean_message(
                    f"internal error: {type(exc).__name__}: {exc}"
                )
            else:
                status = "pass" if outcome.passed else "fail"
                failures = outcome.failures
                message = clean_message(outcome.message)
                if status == "fail":
                    samples_out = sanitize_samples(
                        outcome.samples, max_value_length
                    )

        duration_ms = int(round((time.perf_counter() - check_start) * 1000))
        results.append(
            CheckResult(
                name=check.name,
                type=check.type,
                severity=check.severity,
                description=check.description,
                table=check.table,
                status=status,
                failures=failures,
                message=message,
                samples=samples_out,
                error_kind=error_kind,
                duration_ms=duration_ms,
            )
        )

    total_ms = int(round((time.perf_counter() - run_start) * 1000))
    return RunReport(
        database=database,
        rules_file=rules_file,
        started_at=started_at,
        duration_ms=total_ms,
        results=results,
    )
