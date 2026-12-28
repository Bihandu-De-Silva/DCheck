"""Tests for the engine. Issue #2 starts this file with RunReport unit tests."""

import hashlib
import re
import sqlite3

from conftest import make_db
from dcheck.database import Database
from dcheck.engine import effective_timeout, run_checks
from dcheck.errors import QueryTimeout
from dcheck.models import (
    CheckDef,
    CheckResult,
    RulesConfig,
    RunReport,
    Settings,
)
from dcheck.rules import RULES, Rule


def make_result(
    status: str,
    severity: str = "error",
    error_kind: str | None = None,
) -> CheckResult:
    return CheckResult(
        name="check",
        type="not_null",
        severity=severity,
        description="",
        table="orders",
        status=status,
        failures=1 if status == "fail" else None,
        message="test message",
        samples=[],
        error_kind=error_kind,
        duration_ms=1,
    )


def make_report(*results: CheckResult) -> RunReport:
    return RunReport(
        database="shop.db",
        rules_file="dcheck.toml",
        started_at="2026-12-27T09:00:00Z",
        duration_ms=5,
        results=list(results),
    )


def test_all_pass_gives_exit_zero():
    report = make_report(make_result("pass"), make_result("pass"))
    assert report.summary == {
        "total": 2,
        "passed": 2,
        "failed": 0,
        "warnings": 0,
        "errors": 0,
    }
    assert report.exit_code == 0


def test_warning_failure_gives_exit_zero():
    report = make_report(make_result("fail", severity="warning"))
    assert report.summary == {
        "total": 1,
        "passed": 0,
        "failed": 0,
        "warnings": 1,
        "errors": 0,
    }
    assert report.exit_code == 0


def test_error_severity_failure_gives_exit_one():
    report = make_report(make_result("fail", severity="error"))
    assert report.summary == {
        "total": 1,
        "passed": 0,
        "failed": 1,
        "warnings": 0,
        "errors": 0,
    }
    assert report.exit_code == 1


def test_error_result_plus_failure_gives_exit_two():
    report = make_report(
        make_result("fail", severity="error"),
        make_result("error", severity="error", error_kind="timeout"),
    )
    assert report.summary == {
        "total": 2,
        "passed": 0,
        "failed": 1,
        "warnings": 0,
        "errors": 1,
    }
    assert report.exit_code == 2


def test_error_result_on_warning_check_gives_exit_two():
    report = make_report(
        make_result("error", severity="warning", error_kind="db_error")
    )
    assert report.summary == {
        "total": 1,
        "passed": 0,
        "failed": 0,
        "warnings": 0,
        "errors": 1,
    }
    assert report.exit_code == 2


def test_mixed_report_summary_and_exit_code():
    report = make_report(
        make_result("pass"),
        make_result("fail", severity="error"),
        make_result("fail", severity="warning"),
        make_result("error", severity="error", error_kind="timeout"),
        make_result("error", severity="warning", error_kind="missing_table"),
    )
    summary = report.summary
    assert summary == {
        "total": 5,
        "passed": 1,
        "failed": 1,
        "warnings": 1,
        "errors": 2,
    }
    assert summary["total"] == (
        summary["passed"] + summary["failed"] + summary["warnings"] + summary["errors"]
    )
    assert report.exit_code == 2


def test_summary_key_order():
    report = make_report(make_result("pass"))
    assert list(report.summary) == ["total", "passed", "failed", "warnings", "errors"]


def test_empty_report():
    report = make_report()
    assert report.summary == {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "warnings": 0,
        "errors": 0,
    }
    assert report.exit_code == 0


def make_check(
    index=1,
    name="chk",
    type="not_null",
    severity="error",
    table="t",
    params=None,
    timeout_seconds=None,
    description="",
) -> CheckDef:
    return CheckDef(
        index=index,
        name=name,
        type=type,
        severity=severity,
        description=description,
        timeout_seconds=timeout_seconds,
        table=table,
        params=params if params is not None else {},
    )


def not_null_check(column="id", name="id_not_null", **kw) -> CheckDef:
    return make_check(name=name, type="not_null", params={"column": column}, **kw)


def accepted_check(values, name="v_accepted", severity="error", **kw):
    return make_check(
        name=name,
        type="accepted_values",
        severity=severity,
        params={"column": "v", "values": values, "allow_null": True},
        **kw,
    )


def run_engine(
    tmp_path, tables, checks, *, samples=None, timeout=None, today=None,
    settings=None,
):
    db_path = make_db(tmp_path, tables)
    db = Database(db_path)
    try:
        config = RulesConfig(
            settings=settings or Settings(), checks=list(checks)
        )
        return run_checks(
            config,
            db,
            database="test.db",
            rules_file="dcheck.toml",
            samples=samples,
            timeout=timeout,
            today=today,
        )
    finally:
        db.close()


def test_engine_results_in_file_order_and_summary(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, None)])},
        [
            not_null_check("id", "c1"),
            not_null_check("v", "c2"),
            make_check(
                name="c3", type="row_count", params={"min": 1, "max": None}
            ),
        ],
    )
    assert [r.name for r in report.results] == ["c1", "c2", "c3"]
    assert [r.status for r in report.results] == ["pass", "fail", "pass"]
    assert report.summary == {
        "total": 3,
        "passed": 2,
        "failed": 1,
        "warnings": 0,
        "errors": 0,
    }
    assert report.exit_code == 1


def test_engine_exit_code_all_pass(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [not_null_check()],
    )
    assert report.exit_code == 0
    assert report.summary["passed"] == 1


def test_engine_exit_code_warning_failure(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (v TEXT)", [("bad",)])},
        [accepted_check(["ok"], severity="warning")],
    )
    assert report.results[0].status == "fail"
    assert report.summary["warnings"] == 1
    assert report.exit_code == 0


def test_engine_exit_code_error_failure(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (v TEXT)", [("bad",)])},
        [accepted_check(["ok"], severity="error")],
    )
    assert report.results[0].status == "fail"
    assert report.exit_code == 1


def test_engine_exit_code_error_beats_failure(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (v TEXT)", [("bad",)])},
        [
            not_null_check("id", "missing", table="nope"),
            accepted_check(["ok"], severity="error"),
        ],
    )
    assert report.results[0].status == "error"
    assert report.results[1].status == "fail"
    assert report.exit_code == 2


def test_engine_exit_code_error_on_warning_check(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [not_null_check("id", "missing", table="nope", severity="warning")],
    )
    assert report.results[0].status == "error"
    assert report.exit_code == 2


def test_effective_timeout_precedence():
    settings = Settings(timeout_seconds=30)
    assert effective_timeout(
        not_null_check(timeout_seconds=5), 10, settings
    ) == 5
    assert effective_timeout(not_null_check(), 10, settings) == 10
    assert effective_timeout(not_null_check(), None, settings) == 30
    custom = Settings(timeout_seconds=15)
    assert effective_timeout(not_null_check(), None, custom) == 15


def test_engine_samples_override_zero_hides_samples(tmp_path):
    tables = {"t": ("CREATE TABLE t (v TEXT)", [("a",), ("b",)])}
    (tmp_path / "zero").mkdir()
    hidden = run_engine(
        tmp_path / "zero", tables, [accepted_check(["ok"])], samples=0
    )
    assert hidden.results[0].failures == 2
    assert hidden.results[0].samples == []
    (tmp_path / "default").mkdir()
    shown = run_engine(
        tmp_path / "default", tables, [accepted_check(["ok"])]
    )
    assert shown.results[0].samples == [{"v": "a"}, {"v": "b"}]


def test_engine_missing_table_and_other_checks_run(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [
            not_null_check(
                "id",
                "missing",
                table="nope",
                severity="warning",
                description="desc",
            ),
            not_null_check("id", "ok_check"),
        ],
    )
    bad = report.results[0]
    assert bad.status == "error"
    assert bad.error_kind == "missing_table"
    assert bad.failures is None
    assert bad.samples == []
    assert bad.message == 'table "nope" not found in database'
    assert bad.severity == "warning"
    assert bad.description == "desc"
    assert bad.table == "nope"
    assert report.results[1].status == "pass"
    assert report.exit_code == 2


def test_engine_missing_column(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [not_null_check("nope", "bad_col"), not_null_check("id", "ok_check")],
    )
    bad = report.results[0]
    assert bad.status == "error"
    assert bad.error_kind == "missing_column"
    assert bad.failures is None
    assert bad.samples == []
    assert bad.message == 'column "nope" not found in table "t"'
    assert report.results[1].status == "pass"


def test_engine_case_insensitive_table_and_column(tmp_path):
    report = run_engine(
        tmp_path,
        {
            "Orders": (
                'CREATE TABLE "Orders" ("ID" INTEGER)',
                [(None,), (1,)],
            )
        },
        [not_null_check("id", "ci_check", table="orders")],
    )
    result = report.results[0]
    assert result.status == "fail"
    assert result.failures == 1
    assert result.message == "1 row with NULL in orders.id"


def test_engine_view_accepted(tmp_path):
    db_path = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])}
    )
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("CREATE VIEW v AS SELECT id FROM t")
        conn.commit()
    finally:
        conn.close()
    db = Database(db_path)
    try:
        config = RulesConfig(
            settings=Settings(), checks=[not_null_check("id", "view_check", table="v")]
        )
        report = run_checks(
            config,
            db,
            database=db_path,
            rules_file="dcheck.toml",
            today="2026-12-27",
        )
    finally:
        db.close()
    assert report.results[0].status == "pass"
    assert report.results[0].message == "no NULL values in v.id"


def test_engine_today_hook_reaches_rule_bounds(tmp_path):
    tables = {"t": ("CREATE TABLE t (d TEXT)", [("2026-12-28",)])}
    check = make_check(
        name="dates",
        type="in_range",
        params={"column": "d", "min": None, "max": "today", "allow_null": True},
    )
    (tmp_path / "before").mkdir()
    before = run_engine(
        tmp_path / "before", tables, [check], today="2026-12-27"
    )
    assert before.results[0].status == "fail"
    assert before.results[0].message == (
        "1 row outside the allowed range (max 2026-12-27)"
    )
    (tmp_path / "on").mkdir()
    on = run_engine(tmp_path / "on", tables, [check], today="2026-12-28")
    assert on.results[0].status == "pass"


def test_engine_pass_result_fields_and_timings(tmp_path):
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [not_null_check()],
        today="2026-12-27",
    )
    assert report.database == "test.db"
    assert report.rules_file == "dcheck.toml"
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", report.started_at
    )
    result = report.results[0]
    assert result.status == "pass"
    assert result.failures == 0
    assert result.samples == []
    assert result.error_kind is None
    assert isinstance(result.duration_ms, int)
    assert result.duration_ms >= 0
    assert isinstance(report.duration_ms, int)
    assert report.duration_ms >= 0


def test_engine_custom_sql_write_attempt_is_invalid_sql(tmp_path):
    db_path = make_db(
        tmp_path, {"orders": ("CREATE TABLE orders (id INTEGER)", [(1,)])}
    )
    before = hashlib.sha256(open(db_path, "rb").read()).hexdigest()
    check = make_check(
        name="write_attempt",
        type="custom_sql",
        table=None,
        params={"sql": "SELECT 1; DROP TABLE orders"},
    )
    db = Database(db_path)
    try:
        config = RulesConfig(settings=Settings(), checks=[check])
        report = run_checks(
            config,
            db,
            database=db_path,
            rules_file="dcheck.toml",
            today="2026-12-27",
        )
    finally:
        db.close()
    after = hashlib.sha256(open(db_path, "rb").read()).hexdigest()
    assert before == after
    result = report.results[0]
    assert result.status == "error"
    assert result.error_kind == "invalid_sql"
    assert result.failures is None
    assert result.samples == []
    assert result.message.startswith("invalid SQL: ")
    assert report.exit_code == 2


def test_engine_internal_error_continues_with_other_checks(tmp_path, monkeypatch):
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
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [
            make_check(name="boom", type="boom_rule", table="t"),
            not_null_check("id", "ok_check"),
        ],
    )
    bad = report.results[0]
    assert bad.status == "error"
    assert bad.error_kind == "internal_error"
    assert bad.failures is None
    assert bad.samples == []
    assert bad.message == "internal error: RuntimeError: boom"
    assert report.results[1].status == "pass"
    assert report.exit_code == 2


def test_engine_timeout_and_db_error_mapping(tmp_path, monkeypatch):
    class TimeoutRule(Rule):
        type = "timeout_rule"
        summary = "Timeout."
        fields = frozenset()

        @classmethod
        def validate(cls, raw):
            return {}

        def run(self, db, check, ctx):
            raise QueryTimeout("query timed out")

    class DbErrorRule(Rule):
        type = "db_error_rule"
        summary = "DB error."
        fields = frozenset()

        @classmethod
        def validate(cls, raw):
            return {}

        def run(self, db, check, ctx):
            raise sqlite3.OperationalError("locked")

    monkeypatch.setitem(RULES, "timeout_rule", TimeoutRule)
    monkeypatch.setitem(RULES, "db_error_rule", DbErrorRule)
    report = run_engine(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])},
        [
            make_check(
                name="slow", type="timeout_rule", table="t", timeout_seconds=7
            ),
            make_check(name="dberr", type="db_error_rule", table="t"),
            not_null_check("id", "ok_check"),
        ],
    )
    slow, dberr, ok = report.results
    assert slow.status == "error"
    assert slow.error_kind == "timeout"
    assert slow.message == "check timed out after 7s"
    assert slow.failures is None
    assert slow.samples == []
    assert dberr.status == "error"
    assert dberr.error_kind == "db_error"
    assert dberr.message == "database error: locked"
    assert dberr.failures is None
    assert dberr.samples == []
    assert ok.status == "pass"
    assert report.exit_code == 2
