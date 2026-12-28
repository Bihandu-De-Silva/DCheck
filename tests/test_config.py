"""Tests for the rules file loader and validation (config.py)."""

from pathlib import Path

import pytest

from conftest import write_rules
from dcheck.config import load_rules_file
from dcheck.errors import ConfigError, RulesFileError
from dcheck.models import RulesConfig, Settings

CHECK_BLOCK = """
[[checks]]
name = "orders_id_not_null"
type = "not_null"
table = "orders"
column = "id"
"""


def rules_with_settings(settings_body: str) -> str:
    return f"schema_version = 1\n\n[settings]\n{settings_body}\n" + CHECK_BLOCK


def load_errors(path: str) -> list[str]:
    with pytest.raises(ConfigError) as excinfo:
        load_rules_file(path)
    return excinfo.value.messages


def test_valid_file_without_settings_uses_defaults(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\n" + CHECK_BLOCK)
    config = load_rules_file(path)
    assert isinstance(config, RulesConfig)
    assert config.settings == Settings(30, 3, 60)


def test_valid_file_with_empty_settings_table_uses_defaults(tmp_path):
    path = write_rules(
        tmp_path, "schema_version = 1\n\n[settings]\n\n" + CHECK_BLOCK
    )
    config = load_rules_file(path)
    assert config.settings == Settings(30, 3, 60)


def test_explicit_settings_values_are_loaded(tmp_path):
    path = write_rules(
        tmp_path,
        rules_with_settings(
            "timeout_seconds = 45\nsample_limit = 0\nmax_value_length = 200\n"
        ),
    )
    assert load_rules_file(path).settings == Settings(45, 0, 200)


def test_settings_boundary_values_are_accepted(tmp_path):
    path = write_rules(
        tmp_path,
        rules_with_settings(
            "timeout_seconds = 600\nsample_limit = 20\nmax_value_length = 10\n"
        ),
    )
    assert load_rules_file(path).settings == Settings(600, 20, 10)


def test_missing_schema_version(tmp_path):
    path = write_rules(tmp_path, CHECK_BLOCK)
    assert load_errors(path) == ["top level: missing required key 'schema_version'"]


def test_unsupported_schema_version(tmp_path):
    path = write_rules(tmp_path, "schema_version = 2\n" + CHECK_BLOCK)
    assert load_errors(path) == [
        "top level: unsupported schema_version 2 (expected 1)"
    ]


@pytest.mark.parametrize("value", ['"1"', "true", "1.0"])
def test_schema_version_wrong_type(tmp_path, value):
    path = write_rules(tmp_path, f"schema_version = {value}\n" + CHECK_BLOCK)
    assert load_errors(path) == ["top level: 'schema_version' must be an integer"]


def test_unknown_top_level_key_suggestion(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\ncheck = []\n" + CHECK_BLOCK)
    assert load_errors(path) == [
        "top level: unknown key 'check' (did you mean 'checks'?)"
    ]


def test_unknown_top_level_key_without_suggestion(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\nzzz = 1\n" + CHECK_BLOCK)
    assert load_errors(path) == ["top level: unknown key 'zzz'"]


def test_missing_checks(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\n")
    assert load_errors(path) == ["top level: missing required key 'checks'"]


def test_empty_checks(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\nchecks = []\n")
    assert load_errors(path) == ["top level: checks: must contain at least one check"]


@pytest.mark.parametrize(
    "checks_value",
    ['checks = "x"', "checks = [1]", '[checks]\nname = "x"'],
)
def test_checks_not_an_array_of_tables(tmp_path, checks_value):
    path = write_rules(tmp_path, "schema_version = 1\n" + checks_value + "\n")
    assert load_errors(path) == ["top level: 'checks' must be an array of tables"]


@pytest.mark.parametrize(
    ("settings_body", "expected"),
    [
        (
            "timeout_seconds = 0",
            "settings.timeout_seconds: must be an integer between 1 and 600 (got 0)",
        ),
        (
            "timeout_seconds = 601",
            "settings.timeout_seconds: must be an integer between 1 and 600 (got 601)",
        ),
        (
            "sample_limit = 21",
            "settings.sample_limit: must be an integer between 0 and 20 (got 21)",
        ),
        (
            "max_value_length = 5",
            "settings.max_value_length: must be an integer between 10 and 200 (got 5)",
        ),
    ],
)
def test_settings_range_errors(tmp_path, settings_body, expected):
    path = write_rules(tmp_path, rules_with_settings(settings_body))
    assert load_errors(path) == [expected]


@pytest.mark.parametrize(
    ("settings_body", "expected"),
    [
        ("timeout_seconds = \"30\"", "settings.timeout_seconds: must be an integer"),
        ("sample_limit = true", "settings.sample_limit: must be an integer"),
        ("max_value_length = 60.5", "settings.max_value_length: must be an integer"),
    ],
)
def test_settings_wrong_types(tmp_path, settings_body, expected):
    path = write_rules(tmp_path, rules_with_settings(settings_body))
    assert load_errors(path) == [expected]


def test_unknown_settings_key_suggestion(tmp_path):
    path = write_rules(tmp_path, rules_with_settings("timeout_second = 5"))
    assert load_errors(path) == [
        "settings.timeout_second: unknown key 'timeout_second' "
        "(did you mean 'timeout_seconds'?)"
    ]


def test_settings_not_a_table(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\nsettings = 5\n" + CHECK_BLOCK)
    assert load_errors(path) == ["top level: 'settings' must be a table"]


def test_multiple_problems_all_reported_in_order(tmp_path):
    text = (
        "schema_version = 2\n"
        "zzz = 1\n"
        "\n[settings]\n"
        "sample_limit = 99\n"
        + CHECK_BLOCK
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        "top level: unsupported schema_version 2 (expected 1)",
        "top level: unknown key 'zzz'",
        "settings.sample_limit: must be an integer between 0 and 20 (got 99)",
    ]


def test_missing_file(tmp_path):
    path = str(Path(tmp_path) / "nope.toml")
    with pytest.raises(RulesFileError) as excinfo:
        load_rules_file(path)
    assert str(excinfo.value) == f"rules file not found: {path}"


def test_directory_instead_of_file(tmp_path):
    with pytest.raises(RulesFileError) as excinfo:
        load_rules_file(str(tmp_path))
    assert str(excinfo.value) == f"rules file not found: {tmp_path}"


def test_toml_syntax_error(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\n[[checks]\n")
    with pytest.raises(RulesFileError) as excinfo:
        load_rules_file(path)
    message = str(excinfo.value)
    assert message.startswith(f"{path}: ")
    assert "line" in message


def test_unreadable_file(tmp_path, monkeypatch):
    path = write_rules(tmp_path, "schema_version = 1\n" + CHECK_BLOCK)

    def deny(self, *args, **kwargs):
        raise PermissionError(13, "Permission denied", str(self))

    monkeypatch.setattr(Path, "open", deny)
    with pytest.raises(RulesFileError) as excinfo:
        load_rules_file(path)
    assert str(excinfo.value).startswith(f"{path}: ")


def test_invalid_utf8_file(tmp_path):
    path = tmp_path / "bad.toml"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(RulesFileError) as excinfo:
        load_rules_file(str(path))
    assert str(excinfo.value).startswith(f"{path}: ")


def check_toml(
    name: str = "c1",
    rule_type: str = "not_null",
    extra: str = 'table = "orders"\ncolumn = "id"',
) -> str:
    body = f'name = "{name}"\ntype = "{rule_type}"'
    if extra:
        body += "\n" + extra
    return "schema_version = 1\n\n[[checks]]\n" + body + "\n"


def test_minimal_valid_file_builds_checkdef(tmp_path):
    path = write_rules(tmp_path, "schema_version = 1\n" + CHECK_BLOCK)
    config = load_rules_file(path)
    assert len(config.checks) == 1
    check = config.checks[0]
    assert check.index == 1
    assert check.name == "orders_id_not_null"
    assert check.type == "not_null"
    assert check.severity == "error"
    assert check.description == ""
    assert check.timeout_seconds is None
    assert check.table == "orders"
    assert check.params == {"column": "id"}


def test_valid_multi_check_file_keeps_file_order(tmp_path):
    text = (
        check_toml("first")
        + "\n[[checks]]\n"
        + 'name = "second"\n'
        + 'type = "not_null"\n'
        + 'severity = "warning"\n'
        + 'description = "Second check."\n'
        + "timeout_seconds = 5\n"
        + 'table = "orders"\n'
        + 'column = "total"\n'
    )
    path = write_rules(tmp_path, text)
    checks = load_rules_file(path).checks
    assert [check.index for check in checks] == [1, 2]
    assert [check.name for check in checks] == ["first", "second"]
    assert checks[1].severity == "warning"
    assert checks[1].description == "Second check."
    assert checks[1].timeout_seconds == 5
    assert checks[1].params == {"column": "total"}


def test_unknown_rule_type_with_suggestion(tmp_path):
    path = write_rules(tmp_path, check_toml(rule_type="not_nul", extra='table = "orders"'))
    assert load_errors(path) == [
        'check #1 ("c1"): unknown rule type \'not_nul\' '
        "(did you mean 'not_null'?)"
    ]


def test_unknown_type_skips_rule_checks_but_validates_others(tmp_path):
    text = (
        check_toml("bad", rule_type="bogus", extra='table = "orders"\ncolumn = "id"')
        + "\n[[checks]]\n"
        + 'name = "good"\ntype = "not_null"\ntable = "orders"\ncolumn = "id"\n'
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        'check #1 ("bad"): unknown rule type \'bogus\'',
        'check #1 ("bad"): unknown key \'column\'',
    ]


def test_unknown_key_in_not_null_with_suggestion(tmp_path):
    text = check_toml(extra='table = "orders"\ncolumn = "id"\ncolum = "x"')
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        'check #1 ("c1"): unknown key \'colum\' (did you mean \'column\'?)'
    ]


def test_missing_required_column(tmp_path):
    path = write_rules(tmp_path, check_toml(extra='table = "orders"'))
    assert load_errors(path) == [
        'check #1 ("c1"): missing required key \'column\''
    ]


def test_missing_required_name(tmp_path):
    text = 'schema_version = 1\n\n[[checks]]\ntype = "not_null"\ntable = "orders"\ncolumn = "id"\n'
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        "check #1: missing required key 'name'",
    ]


def test_duplicate_check_names(tmp_path):
    block = (
        '\n[[checks]]\nname = "dup"\ntype = "not_null"\n'
        'table = "orders"\ncolumn = "id"\n'
    )
    path = write_rules(tmp_path, "schema_version = 1\n" + block + block)
    assert load_errors(path) == [
        'check #2 ("dup"): duplicate check name'
    ]


def test_bad_name_reports_without_name_in_prefix(tmp_path):
    path = write_rules(tmp_path, check_toml("has space"))
    assert load_errors(path) == [
        "check #1: 'name' must match "
        "^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"
    ]


def test_bad_table_identifier(tmp_path):
    text = check_toml(extra='table = "orders; DROP TABLE orders"\ncolumn = "id"')
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        'check #1 ("c1"): \'table\' must be a valid identifier '
        "(letters, digits, underscore; must not start with a digit)"
    ]


def test_invalid_severity(tmp_path):
    path = write_rules(tmp_path, check_toml(extra='table = "orders"\ncolumn = "id"\nseverity = "fatal"'))
    assert load_errors(path) == [
        'check #1 ("c1"): \'severity\' must be \'error\' or \'warning\''
    ]


@pytest.mark.parametrize(
    "value", ['"30"', "true", "1.5"]
)
def test_check_timeout_wrong_type(tmp_path, value):
    text = check_toml(
        extra=f'table = "orders"\ncolumn = "id"\ntimeout_seconds = {value}'
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        'check #1 ("c1"): \'timeout_seconds\' must be an integer'
    ]


@pytest.mark.parametrize("value", [0, 601])
def test_check_timeout_out_of_range(tmp_path, value):
    text = check_toml(
        extra=f'table = "orders"\ncolumn = "id"\ntimeout_seconds = {value}'
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        f'check #1 ("c1"): \'timeout_seconds\' must be between 1 and 600 '
        f"(got {value})"
    ]


def test_description_too_long(tmp_path):
    long_text = "x" * 501
    text = check_toml(
        extra=f'table = "orders"\ncolumn = "id"\ndescription = "{long_text}"'
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        'check #1 ("c1"): \'description\' must be at most 500 characters'
    ]


def test_several_check_errors_reported_in_file_order(tmp_path):
    text = (
        check_toml("a", extra='')  # missing table and column
        + "\n[[checks]]\n"
        + 'name = "b"\ntype = "bogus"\n'
        + "\n[[checks]]\n"
        + 'name = "c"\ntype = "not_null"\ntable = "orders"\ncolumn = "id"\n'
        + 'severity = "fatal"\n'
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        'check #1 ("a"): missing required key \'table\'',
        'check #1 ("a"): missing required key \'column\'',
        'check #2 ("b"): unknown rule type \'bogus\'',
        'check #3 ("c"): \'severity\' must be \'error\' or \'warning\'',
    ]


def test_top_settings_and_check_errors_together(tmp_path):
    text = (
        "schema_version = 2\n"
        "\n[settings]\n"
        "sample_limit = 99\n"
        "\n[[checks]]\n"
        'name = "c1"\ntype = "not_null"\ntable = "orders"\n'
    )
    path = write_rules(tmp_path, text)
    assert load_errors(path) == [
        "top level: unsupported schema_version 2 (expected 1)",
        "settings.sample_limit: must be an integer between 0 and 20 (got 99)",
        'check #1 ("c1"): missing required key \'column\'',
    ]


def test_example_rules_file_appendix_a():
    path = Path(__file__).resolve().parents[1] / "examples" / "dcheck.toml"
    config = load_rules_file(str(path))
    assert config.settings == Settings(30, 3, 60)
    assert len(config.checks) == 11
    assert [check.name for check in config.checks] == [
        "customers_id_not_null",
        "customers_email_unique",
        "customers_created_not_future",
        "orders_id_not_null",
        "orders_status_accepted",
        "orders_total_in_range",
        "orders_customer_fk",
        "orders_order_date_not_future",
        "orders_row_count",
        "orders_coupon_format",
        "orders_shipped_positive",
    ]
    assert config.checks[9].severity == "warning"
    assert config.checks[10].description == (
        "A shipped order must have a positive total."
    )
