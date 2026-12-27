"""Tests for the engine. Issue #2 starts this file with RunReport unit tests."""

from dcheck.models import CheckResult, RunReport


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
