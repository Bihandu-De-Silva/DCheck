"""Tests for the dcheck command line interface (issues #22+)."""

import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click.testing

from conftest import build_report, make_db, run_cli, write_rules
from dcheck.cli import use_color
from dcheck.models import CheckResult
from dcheck.report import render_text

PASS_RULES = """schema_version = 1

[[checks]]
name = "id_not_null"
type = "not_null"
table = "t"
column = "id"
"""

WARN_RULES = """schema_version = 1

[[checks]]
name = "v_accepted"
type = "accepted_values"
table = "t"
column = "v"
values = ["ok"]
severity = "warning"
"""

FAIL_RULES = """schema_version = 1

[[checks]]
name = "v_accepted"
type = "accepted_values"
table = "t"
column = "v"
values = ["ok"]
"""

MIXED_RULES = """schema_version = 1

[[checks]]
name = "id_not_null"
type = "not_null"
table = "t"
column = "id"

[[checks]]
name = "v_accepted"
type = "accepted_values"
table = "t"
column = "v"
values = ["ok"]
"""


def make_db_ok(tmp_path):
    return make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, "ok")])}
    )


def test_cli_run_help_lists_all_options():
    code, out, err = run_cli(["run", "--help"])
    assert code == 0
    assert err == ""
    flat = " ".join(out.split())
    for option in (
        "--db",
        "--rules",
        "--format",
        "--samples",
        "--timeout",
        "--output",
        "--no-color",
        "--quiet",
    ):
        assert option in flat
    assert (
        "Path to the SQLite database file. It is opened read-only." in flat
    )
    assert "Path to the rules file (TOML)." in flat
    assert "Output format." in flat
    assert (
        "Failing rows to show per check. Overrides settings.sample_limit."
        in flat
    )
    assert (
        "Per-check timeout in seconds. Overrides settings.timeout_seconds."
        in flat
    )
    assert "Write the report to this file instead of stdout." in flat
    assert "Do not use colors." in flat
    assert (
        "Show only checks that did not pass, plus the summary "
        "(text format only)." in flat
    )


def test_cli_version():
    code, out, err = run_cli(["--version"])
    assert code == 0
    assert out.strip() == "dcheck 0.1.0"
    assert err == ""


def test_cli_no_arguments_prints_help():
    code, out, err = run_cli([])
    assert code == 0
    assert "Usage:" in out
    assert "run" in out
    assert "validate" in out
    assert err == ""


def test_cli_run_all_pass(tmp_path):
    db = make_db_ok(tmp_path)
    rules = write_rules(tmp_path, PASS_RULES)
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 0
    assert err == ""
    assert (
        "Summary: 1 passed, 0 failed, 0 warnings, 0 errors in " in out
    )
    assert "PASS" in out


def test_cli_run_warning_only_failure(tmp_path):
    db = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, "bad")])}
    )
    rules = write_rules(tmp_path, WARN_RULES)
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 0
    assert err == ""
    assert "1 warning" in out
    assert "FAIL" in out


def test_cli_run_missing_db(tmp_path):
    rules = write_rules(tmp_path, PASS_RULES)
    missing = tmp_path / "missing.db"
    code, out, err = run_cli(
        ["run", "--db", str(missing), "--rules", rules]
    )
    assert code == 2
    assert out == ""
    assert "ERROR: database file not found: " in err
    assert not missing.exists()


def test_cli_run_missing_rules_checked_before_db(tmp_path):
    missing_rules = tmp_path / "missing.toml"
    missing_db = tmp_path / "missing.db"
    code, out, err = run_cli(
        ["run", "--db", str(missing_db), "--rules", str(missing_rules)]
    )
    assert code == 2
    assert out == ""
    assert "ERROR: rules file not found: " in err
    assert not missing_db.exists()


def test_cli_run_invalid_rules(tmp_path):
    db = make_db_ok(tmp_path)
    bad_rules = """schema_version = 1

[[checks]]
name = "bad"
type = "not_null"
table = "t"
column = "bad name"
"""
    rules = write_rules(tmp_path, bad_rules)
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 2
    assert out == ""
    assert f"ERROR: invalid rules file: {rules}" in err
    lines = err.splitlines()
    assert lines[0] == f"ERROR: invalid rules file: {rules}"
    assert lines[1].startswith('  - check #1 ("bad"): ')
    assert "valid identifier" in lines[1]


def test_cli_run_bad_format_is_usage_error(tmp_path):
    db = make_db_ok(tmp_path)
    rules = write_rules(tmp_path, PASS_RULES)
    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--format", "xml"]
    )
    assert code == 2
    assert out == ""
    assert "Invalid value" in err


def test_cli_run_samples_zero_hides_samples(tmp_path):
    db = make_db(
        tmp_path,
        {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, "a"), (2, "b")])},
    )
    rules = write_rules(tmp_path, FAIL_RULES)
    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--samples", "0"]
    )
    assert code == 1
    assert "FAIL" in out
    assert "2 rows not in the accepted list" in out
    assert "samples:" not in out
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 1
    assert "samples:" in out


def test_cli_run_quiet_hides_pass_rows(tmp_path):
    db = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, "bad")])}
    )
    rules = write_rules(tmp_path, MIXED_RULES)
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 1
    assert "PASS" in out
    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--quiet"]
    )
    assert code == 1
    assert err == ""
    assert "PASS" not in out
    assert "FAIL" in out
    assert "Summary: 1 passed, 1 failed, 0 warnings, 0 errors in " in out


def test_cli_run_quiet_ignored_for_json(tmp_path):
    db = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, "bad")])}
    )
    rules = write_rules(tmp_path, MIXED_RULES)
    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--quiet", "--format", "json"]
    )
    assert code == 1
    assert err == ""
    obj = json.loads(out)
    assert len(obj["checks"]) == 2
    assert [c["status"] for c in obj["checks"]] == ["pass", "fail"]


def test_cli_run_output_json_file(tmp_path):
    db = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER, v TEXT)", [(1, "bad")])}
    )
    rules = write_rules(tmp_path, FAIL_RULES)
    out_path = tmp_path / "report.json"
    code, out, err = run_cli(
        [
            "run",
            "--db",
            db,
            "--rules",
            rules,
            "--format",
            "json",
            "--output",
            str(out_path),
        ]
    )
    assert code == 1
    assert err == ""
    assert out.strip() == f"Report written to {out_path}"
    text = out_path.read_text(encoding="utf-8")
    assert text.endswith("\n")
    assert "\x1b" not in text
    obj = json.loads(text)
    assert obj["summary"]["failed"] == 1
    assert obj["checks"][0]["status"] == "fail"


def test_cli_run_output_missing_folder(tmp_path):
    db = make_db_ok(tmp_path)
    rules = write_rules(tmp_path, PASS_RULES)
    out_path = tmp_path / "missing" / "report.json"
    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--output", str(out_path)]
    )
    assert code == 2
    assert out == ""
    assert "ERROR: cannot write report to " in err


def test_cli_run_fake_tty_color_and_no_color(monkeypatch, tmp_path):
    db = make_db_ok(tmp_path)
    rules = write_rules(tmp_path, PASS_RULES)
    monkeypatch.setattr(
        click.testing._NamedTextIOWrapper, "isatty", lambda self: True
    )
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 0
    assert "\x1b[" in out
    assert "PASS" in out

    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--no-color"]
    )
    assert code == 0
    assert "\x1b" not in out
    assert "PASS" in out

    monkeypatch.setenv("NO_COLOR", "1")
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 0
    assert "\x1b" not in out
    assert "PASS" in out


def test_use_color_combinations():
    assert use_color(False, {}, True) is True
    assert use_color(True, {}, True) is False
    assert use_color(False, {"NO_COLOR": ""}, True) is False
    assert use_color(False, {"NO_COLOR": "1"}, True) is False
    assert use_color(False, {}, False) is False
    assert use_color(True, {"NO_COLOR": "1"}, False) is False


def test_render_text_color_switch():
    row = CheckResult(
        name="chk",
        type="not_null",
        severity="error",
        description="",
        table="t",
        status="pass",
        failures=0,
        message="ok",
        samples=[],
        error_kind=None,
        duration_ms=1,
    )
    report = build_report([row], duration_ms=10)
    assert "\x1b[" in render_text(report, color=True)
    assert "\x1b" not in render_text(report, color=False)


def test_cli_run_paths_with_spaces(tmp_path):
    folder = tmp_path / "dir with spaces"
    folder.mkdir()
    db = make_db(
        folder, {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])}
    )
    rules = write_rules(tmp_path, PASS_RULES, name="my rules.toml")
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 0
    assert err == ""
    assert "Summary: 1 passed, 0 failed, 0 warnings, 0 errors in " in out


def test_cli_run_missing_table_error_row(tmp_path):
    db = make_db(
        tmp_path, {"t": ("CREATE TABLE t (id INTEGER)", [(1,)])}
    )
    rules_text = """schema_version = 1

[[checks]]
name = "missing_table_check"
type = "not_null"
table = "missing"
column = "id"

[[checks]]
name = "id_not_null"
type = "not_null"
table = "t"
column = "id"
"""
    rules = write_rules(tmp_path, rules_text)
    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 2
    assert err == ""
    assert "ERROR" in out
    assert 'table "missing" not found in database' in out
    assert "PASS" in out
    assert "Summary: 1 passed, 0 failed, 0 warnings, 1 errors in " in out


def test_cli_validate_single_check(tmp_path):
    rules = write_rules(tmp_path, PASS_RULES)
    code, out, err = run_cli(["validate", "--rules", rules])
    assert code == 0
    assert out == "OK: 1 check\n"
    assert err == ""


def test_cli_validate_invalid_rules(tmp_path):
    bad_rules = """schema_version = 1

[[checks]]
name = "bad"
type = "not_null"
table = "t"
column = "bad name"
"""
    rules = write_rules(tmp_path, bad_rules)
    code, out, err = run_cli(["validate", "--rules", rules])
    assert code == 2
    assert out == ""
    assert f"ERROR: invalid rules file: {rules}" in err
    assert '  - check #1 ("bad"): ' in err


def test_cli_validate_missing_rules_file(tmp_path):
    missing = tmp_path / "missing.toml"
    code, out, err = run_cli(["validate", "--rules", str(missing)])
    assert code == 2
    assert out == ""
    assert "ERROR: rules file not found: " in err


def test_cli_rules_output():
    code, out, err = run_cli(["rules"])
    assert code == 0
    assert err == ""
    expected = (
        "Built-in rule types (8):\n"
        "\n"
        "  accepted_values   Column values must be in a fixed list.\n"
        "  custom_sql        Your own SELECT query. Each returned row is a failure.\n"
        "  foreign_key       Every value must exist in another table's column.\n"
        "  in_range          Numbers or ISO dates must fall inside min/max bounds.\n"
        "  not_null          Column must not contain NULL.\n"
        "  regex_match       Text values must match a regular expression.\n"
        "  row_count         Table must have between min and max rows.\n"
        "  unique            Column (or column set) must not repeat.\n"
    )
    assert out == expected


def test_cli_init_creates_template_and_validates(tmp_path):
    code, out, err = run_cli(["init"], cwd=tmp_path)
    assert code == 0
    assert out == "Created dcheck.toml\n"
    assert err == ""
    path = tmp_path / "dcheck.toml"
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines[0] == (
        "# dcheck rules file. schema_version must stay the first key."
    )
    assert lines[1] == (
        "# Rule reference: run `dcheck rules` or see README.md."
    )
    assert lines[2] == (
        "# Validate without a database: dcheck validate --rules <this file>"
    )
    assert lines[3] == "schema_version = 1"

    code, out, err = run_cli(
        ["validate", "--rules", "dcheck.toml"], cwd=tmp_path
    )
    assert code == 0
    assert out == "OK: 11 checks\n"
    assert err == ""

    code, out, err = run_cli(["init"], cwd=tmp_path)
    assert code == 2
    assert out == ""
    assert err == (
        "ERROR: dcheck.toml already exists (use --force to overwrite)\n"
    )
    assert path.read_text(encoding="utf-8") == text

    path.write_text("broken", encoding="utf-8")
    code, out, err = run_cli(["init", "--force"], cwd=tmp_path)
    assert code == 0
    assert out == "Created dcheck.toml\n"
    assert err == ""
    assert path.read_text(encoding="utf-8") == text


def test_cli_init_missing_directory(tmp_path):
    target = tmp_path / "missing" / "dir" / "x.toml"
    code, out, err = run_cli(["init", "--path", str(target)])
    assert code == 2
    assert out == ""
    assert "ERROR: cannot write " in err
    assert str(target) in err


def test_cli_init_custom_path_with_spaces(tmp_path):
    target = tmp_path / "my rules.toml"
    code, out, err = run_cli(["init", "--path", str(target)])
    assert code == 0
    assert out == f"Created {target}\n"
    assert err == ""
    code, out, err = run_cli(["validate", "--rules", str(target)])
    assert code == 0
    assert out == "OK: 11 checks\n"


def test_cli_example_run(tmp_path):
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
    assert (tmp_path / "shop.db").exists()

    db = str(tmp_path / "shop.db")
    rules = str(root / "examples" / "dcheck.toml")
    today = datetime.now(timezone.utc).date()
    day_t = today.isoformat()
    day_t7 = (today + timedelta(days=7)).isoformat()

    code, out, err = run_cli(
        ["run", "--db", db, "--rules", rules, "--format", "json"]
    )
    assert code == 1
    assert err == ""
    obj = json.loads(out)
    assert obj["summary"] == {
        "total": 11,
        "passed": 4,
        "failed": 6,
        "warnings": 1,
        "errors": 0,
    }
    expected = [
        (
            "customers_id_not_null",
            "not_null",
            "error",
            "pass",
            0,
            "no NULL values in customers.id",
            [],
        ),
        (
            "customers_email_unique",
            "unique",
            "error",
            "fail",
            2,
            "2 rows share 1 duplicate value in customers.email",
            [{"email": "ana@example.com", "occurrences": 2}],
        ),
        (
            "customers_created_not_future",
            "in_range",
            "error",
            "pass",
            0,
            "all values in customers.created_at are in range",
            [],
        ),
        (
            "orders_id_not_null",
            "not_null",
            "error",
            "pass",
            0,
            "no NULL values in orders.id",
            [],
        ),
        (
            "orders_status_accepted",
            "accepted_values",
            "error",
            "fail",
            1,
            "1 row not in the accepted list",
            [{"status": "pendig"}],
        ),
        (
            "orders_total_in_range",
            "in_range",
            "error",
            "fail",
            1,
            "1 row outside the allowed range (min 0)",
            [{"total": -10.0}],
        ),
        (
            "orders_customer_fk",
            "foreign_key",
            "error",
            "fail",
            1,
            "1 row has orders.customer_id values missing from "
            "customers.id",
            [{"customer_id": 99}],
        ),
        (
            "orders_order_date_not_future",
            "in_range",
            "error",
            "fail",
            1,
            f"1 row outside the allowed range (max {day_t})",
            [{"order_date": day_t7}],
        ),
        (
            "orders_row_count",
            "row_count",
            "error",
            "pass",
            None,
            "table orders has 9 rows",
            [],
        ),
        (
            "orders_coupon_format",
            "regex_match",
            "warning",
            "fail",
            1,
            "1 row does not match the pattern",
            [{"coupon_code": "ab-1"}],
        ),
        (
            "orders_shipped_positive",
            "custom_sql",
            "error",
            "fail",
            1,
            "query returned 1 row",
            [{"id": 9, "status": "shipped", "total": 0.0}],
        ),
    ]
    assert len(obj["checks"]) == 11
    for check, want in zip(obj["checks"], expected):
        name, type_, severity, status, failures, message, samples = want
        assert check["name"] == name
        assert check["type"] == type_
        assert check["severity"] == severity
        assert check["status"] == status
        assert check["failures"] == failures
        assert check["message"] == message
        assert check["samples"] == samples

    code, out, err = run_cli(["run", "--db", db, "--rules", rules])
    assert code == 1
    assert err == ""
    assert "PASS" in out
    assert "FAIL" in out
    assert (
        "Summary: 4 passed, 6 failed, 1 warning, 0 errors in " in out
    )
