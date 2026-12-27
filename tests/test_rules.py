"""Tests for rule types. Issue #3 starts this file with registry tests."""

from typing import Any

import pytest

from conftest import make_db, write_rules
from dcheck.config import load_rules_file
from dcheck.database import Database
from dcheck.errors import ConfigError
from dcheck.models import CheckDef, RuleOutcome, RunContext
from dcheck.rules import RULES, Rule, get_rule, register


class DummyRule(Rule):
    type = "dummy_test_rule"
    summary = "Dummy rule for registry tests."
    fields = frozenset({"column"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        return {"column": raw["column"]}

    def run(self, db: Any, check: CheckDef, ctx: RunContext) -> RuleOutcome:
        return RuleOutcome(True, 0, "ok", [])


@pytest.fixture
def registered_dummy():
    register(DummyRule)
    try:
        yield DummyRule
    finally:
        RULES.pop(DummyRule.type, None)


def make_rule_class(class_name: str, rule_type: str | None) -> type[Rule]:
    """Build a minimal concrete Rule subclass for registry tests."""
    namespace: dict[str, Any] = {
        "summary": "Minimal rule for registry tests.",
        "fields": frozenset(),
        "validate": classmethod(lambda cls, raw: {}),
        "run": lambda self, db, check, ctx: RuleOutcome(True, 0, "ok", []),
    }
    if rule_type is not None:
        namespace["type"] = rule_type
    return type(class_name, (Rule,), namespace)


def make_check(table: str | None) -> CheckDef:
    return CheckDef(
        index=1,
        name="dummy_check",
        type="dummy_test_rule",
        severity="error",
        description="",
        timeout_seconds=None,
        table=table,
        params={"column": "id"},
    )


def test_register_adds_rule_to_registry(registered_dummy):
    assert RULES["dummy_test_rule"] is DummyRule


def test_register_returns_the_class():
    RULES.pop(DummyRule.type, None)
    try:
        assert register(DummyRule) is DummyRule
    finally:
        RULES.pop(DummyRule.type, None)


def test_duplicate_registration_raises_value_error(registered_dummy):
    with pytest.raises(ValueError):
        register(DummyRule)


def test_register_rejects_empty_type():
    with pytest.raises(ValueError):
        register(make_rule_class("NoTypeRule", ""))
    assert "" not in RULES


def test_register_rejects_missing_type():
    with pytest.raises(ValueError):
        register(make_rule_class("MissingTypeRule", None))


def test_get_rule_returns_class(registered_dummy):
    assert get_rule("dummy_test_rule") is DummyRule


def test_get_rule_unknown_type_raises_key_error():
    with pytest.raises(KeyError):
        get_rule("no_such_rule_type")


def test_default_targets_with_table():
    rule = DummyRule()
    assert rule.targets(make_check("orders")) == [("orders", None)]


def test_default_targets_without_table():
    rule = DummyRule()
    assert rule.targets(make_check(None)) == []


def test_rule_is_abstract():
    with pytest.raises(TypeError):
        Rule()


def make_not_null_check(column: str = "id", table: str = "t") -> CheckDef:
    return CheckDef(
        index=1,
        name="nn",
        type="not_null",
        severity="error",
        description="",
        timeout_seconds=None,
        table=table,
        params={"column": column},
    )


def run_not_null(tmp_path, rows, column="id", table="t"):
    db_path = make_db(
        tmp_path,
        {table: (f"CREATE TABLE {table} (id INTEGER, name TEXT)", rows)},
    )
    db = Database(db_path)
    try:
        check = make_not_null_check(column=column, table=table)
        ctx = RunContext(today="2026-12-27", sample_limit=3)
        return get_rule("not_null")().run(db, check, ctx)
    finally:
        db.close()


def test_not_null_pass(tmp_path):
    outcome = run_not_null(tmp_path, [(1, "a"), (2, "b")])
    assert outcome.passed is True
    assert outcome.failures == 0
    assert outcome.message == "no NULL values in t.id"
    assert outcome.samples == []


def test_not_null_fail(tmp_path):
    outcome = run_not_null(tmp_path, [(1, "a"), (None, "b"), (None, "c"), (4, "d")])
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == "2 rows with NULL in t.id"
    assert outcome.samples == [{"id": None}, {"id": None}]


def test_not_null_empty_table_passes(tmp_path):
    outcome = run_not_null(tmp_path, [])
    assert outcome.passed is True
    assert outcome.failures == 0
    assert outcome.message == "no NULL values in t.id"
    assert outcome.samples == []


def test_not_null_only_nulls_fails_all_rows(tmp_path):
    outcome = run_not_null(tmp_path, [(None, "a"), (None, "b")])
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == "2 rows with NULL in t.id"
    assert outcome.samples == [{"id": None}, {"id": None}]


def test_not_null_single_failure_message(tmp_path):
    outcome = run_not_null(tmp_path, [(None, "a")])
    assert outcome.failures == 1
    assert outcome.message == "1 row with NULL in t.id"


def test_not_null_targets():
    check = make_not_null_check()
    assert get_rule("not_null").targets(check) == [("t", "id")]


def test_not_null_config_missing_column(tmp_path):
    path = write_rules(
        tmp_path,
        'schema_version = 1\n\n[[checks]]\nname = "orders_id_not_null"\n'
        'type = "not_null"\ntable = "orders"\n',
    )
    with pytest.raises(ConfigError) as excinfo:
        load_rules_file(path)
    assert excinfo.value.messages == [
        'check #1 ("orders_id_not_null"): missing required key \'column\''
    ]


def test_not_null_config_bad_identifier(tmp_path):
    path = write_rules(
        tmp_path,
        'schema_version = 1\n\n[[checks]]\nname = "orders_id_not_null"\n'
        'type = "not_null"\ntable = "orders"\ncolumn = "bad col"\n',
    )
    with pytest.raises(ConfigError) as excinfo:
        load_rules_file(path)
    assert excinfo.value.messages == [
        'check #1 ("orders_id_not_null"): \'column\' must be a valid '
        "identifier (letters, digits, underscore; must not start with a digit)"
    ]


def make_unique_check(columns: list[str], table: str = "t") -> CheckDef:
    return CheckDef(
        index=1,
        name="uq",
        type="unique",
        severity="error",
        description="",
        timeout_seconds=None,
        table=table,
        params={"columns": columns},
    )


def run_unique(tmp_path, create_sql: str, rows, columns: list[str], table="t"):
    db_path = make_db(tmp_path, {table: (create_sql, rows)})
    db = Database(db_path)
    try:
        check = make_unique_check(columns, table=table)
        ctx = RunContext(today="2026-12-27", sample_limit=3)
        return get_rule("unique")().run(db, check, ctx)
    finally:
        db.close()


def test_unique_single_column_pass(tmp_path):
    outcome = run_unique(
        tmp_path,
        "CREATE TABLE t (email TEXT)",
        [("a@x.com",), ("b@x.com",), (None,), (None,)],
        ["email"],
    )
    assert outcome.passed is True
    assert outcome.failures == 0
    assert outcome.message == "no duplicates in t.email"
    assert outcome.samples == []


def test_unique_single_column_fail(tmp_path):
    outcome = run_unique(
        tmp_path,
        "CREATE TABLE t (email TEXT)",
        [("a@x.com",), ("a@x.com",), ("b@x.com",)],
        ["email"],
    )
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == "2 rows share 1 duplicate value in t.email"
    assert outcome.samples == [{"email": "a@x.com", "occurrences": 2}]


def test_unique_composite_and_group_order(tmp_path):
    outcome = run_unique(
        tmp_path,
        "CREATE TABLE t (a INTEGER, b INTEGER)",
        [(1, 1), (1, 1), (1, 2), (2, 2), (2, 2), (2, 2)],
        ["a", "b"],
    )
    assert outcome.passed is False
    assert outcome.failures == 5
    assert outcome.message == (
        "5 rows share 2 duplicate values in t.a, b"
    )
    assert outcome.samples == [
        {"a": 2, "b": 2, "occurrences": 3},
        {"a": 1, "b": 1, "occurrences": 2},
    ]


def test_unique_null_keys_skipped(tmp_path):
    outcome = run_unique(
        tmp_path,
        "CREATE TABLE t (a INTEGER, b INTEGER)",
        [(1, None), (1, None), (1, 2), (1, 2)],
        ["a", "b"],
    )
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == "2 rows share 1 duplicate value in t.a, b"
    assert outcome.samples == [{"a": 1, "b": 2, "occurrences": 2}]


def test_unique_occurrences_column_deduplicated(tmp_path):
    outcome = run_unique(
        tmp_path,
        "CREATE TABLE t (occurrences INTEGER)",
        [(1,), (1,)],
        ["occurrences"],
    )
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.samples == [{"occurrences": 1, "occurrences_2": 2}]


def test_unique_single_failure_message(tmp_path):
    outcome = run_unique(
        tmp_path,
        "CREATE TABLE t (email TEXT)",
        [("a@x.com",), ("a@x.com",), ("a@x.com",)],
        ["email"],
    )
    assert outcome.failures == 3
    assert outcome.message == "3 rows share 1 duplicate value in t.email"


def test_unique_config_errors(tmp_path):
    cases = [
        (
            'column = "a"\ncolumns = ["b", "c"]',
            "exactly one of 'column' or 'columns' is required",
        ),
        ("", "exactly one of 'column' or 'columns' is required"),
        ("columns = \"ab\"", "'columns' must be an array"),
        (
            'columns = ["a"]',
            "'columns' must contain at least 2 items",
        ),
        (
            'columns = ["a", "a"]',
            "'columns' must not contain duplicates",
        ),
        (
            "columns = [" + ", ".join(f'"c{i}"' for i in range(11)) + "]",
            "'columns' must contain at most 10 items",
        ),
        (
            'columns = ["a", "bad col"]',
            "'columns' must be a valid identifier "
            "(letters, digits, underscore; must not start with a digit)",
        ),
    ]
    for extra, expected in cases:
        body = (
            'schema_version = 1\n\n[[checks]]\nname = "uq"\n'
            'type = "unique"\ntable = "t"\n'
        )
        if extra:
            body += extra + "\n"
        path = write_rules(tmp_path, body, name="case.toml")
        with pytest.raises(ConfigError) as excinfo:
            load_rules_file(path)
        assert excinfo.value.messages == [
            f'check #1 ("uq"): {expected}'
        ]


def make_accepted_check(
    values: list, column: str = "status", allow_null: bool = True, table="t"
) -> CheckDef:
    return CheckDef(
        index=1,
        name="av",
        type="accepted_values",
        severity="error",
        description="",
        timeout_seconds=None,
        table=table,
        params={"column": column, "values": values, "allow_null": allow_null},
    )


def run_accepted(tmp_path, create_sql, rows, values, column="status", allow_null=True):
    db_path = make_db(tmp_path, {"t": (create_sql, rows)})
    db = Database(db_path)
    try:
        check = make_accepted_check(values, column=column, allow_null=allow_null)
        ctx = RunContext(today="2026-12-27", sample_limit=3)
        return get_rule("accepted_values")().run(db, check, ctx)
    finally:
        db.close()


def test_accepted_values_pass(tmp_path):
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (status TEXT)",
        [("paid",), ("pending",), ("paid",)],
        ["paid", "pending"],
    )
    assert outcome.passed is True
    assert outcome.failures == 0
    assert outcome.message == "all values in t.status are accepted"
    assert outcome.samples == []


def test_accepted_values_fail(tmp_path):
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (status TEXT)",
        [("paid",), ("pendig",)],
        ["paid", "pending"],
    )
    assert outcome.passed is False
    assert outcome.failures == 1
    assert outcome.message == "1 row not in the accepted list"
    assert outcome.samples == [{"status": "pendig"}]


def test_accepted_values_null_skipped_by_default(tmp_path):
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (status TEXT)",
        [(None,), ("paid",)],
        ["paid"],
    )
    assert outcome.passed is True
    assert outcome.failures == 0


def test_accepted_values_allow_null_false_counts_nulls(tmp_path):
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (status TEXT)",
        [(None,), ("paid",), ("pendig",)],
        ["paid"],
        allow_null=False,
    )
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == "2 rows not in the accepted list"
    assert outcome.samples == [{"status": None}, {"status": "pendig"}]


def test_accepted_values_numbers_and_booleans(tmp_path):
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(1,), (2,), (3,)],
        [True, 2],
        column="v",
    )
    assert outcome.passed is False
    assert outcome.failures == 1
    assert outcome.samples == [{"v": 3}]


def test_accepted_values_float_matches_integer_affinity(tmp_path):
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (v REAL)",
        [(1.5,), (2.0,)],
        [1.5, 2],
        column="v",
    )
    assert outcome.passed is True
    assert outcome.failures == 0


def test_accepted_values_string_with_sql_is_literal(tmp_path):
    tricky = "x') OR 1=1 --"
    outcome = run_accepted(
        tmp_path,
        "CREATE TABLE t (s TEXT)",
        [(tricky,), ("other",)],
        [tricky],
        column="s",
    )
    assert outcome.passed is False
    assert outcome.failures == 1
    assert outcome.samples == [{"s": "other"}]


def test_accepted_values_config_errors(tmp_path):
    cases = [
        ("values = []", "'values' must contain at least one item"),
        (
            "values = [" + ", ".join(str(i) for i in range(501)) + "]",
            "'values' must contain at most 500 items",
        ),
        ('values = "a"', "'values' must be an array"),
        (
            "values = [1, nan]",
            "'values' must contain only finite numbers",
        ),
        (
            "values = [1, inf]",
            "'values' must contain only finite numbers",
        ),
        (
            "values = [1, [2]]",
            "'values' must contain only strings, numbers, or booleans",
        ),
        (
            'values = ["a"]\nallow_null = "yes"',
            "'allow_null' must be true or false",
        ),
    ]
    for extra, expected in cases:
        body = (
            'schema_version = 1\n\n[[checks]]\nname = "av"\n'
            'type = "accepted_values"\ntable = "t"\ncolumn = "status"\n'
            + extra
            + "\n"
        )
        path = write_rules(tmp_path, body, name="case.toml")
        with pytest.raises(ConfigError) as excinfo:
            load_rules_file(path)
        assert excinfo.value.messages == [f'check #1 ("av"): {expected}']


def make_in_range_check(
    min_bound=None,
    max_bound=None,
    column: str = "v",
    allow_null: bool = True,
    table: str = "t",
) -> CheckDef:
    return CheckDef(
        index=1,
        name="ir",
        type="in_range",
        severity="error",
        description="",
        timeout_seconds=None,
        table=table,
        params={
            "column": column,
            "min": min_bound,
            "max": max_bound,
            "allow_null": allow_null,
        },
    )


def run_in_range(
    tmp_path,
    create_sql,
    rows,
    min_bound=None,
    max_bound=None,
    column="v",
    allow_null=True,
    today="2026-12-27",
):
    db_path = make_db(tmp_path, {"t": (create_sql, rows)})
    db = Database(db_path)
    try:
        check = make_in_range_check(
            min_bound, max_bound, column=column, allow_null=allow_null
        )
        ctx = RunContext(today=today, sample_limit=3)
        return get_rule("in_range")().run(db, check, ctx)
    finally:
        db.close()


def test_in_range_min_only(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(-1,), (0,), (5,)],
        min_bound=0,
    )
    assert outcome.passed is False
    assert outcome.failures == 1
    assert outcome.message == "1 row outside the allowed range (min 0)"
    assert outcome.samples == [{"v": -1}]


def test_in_range_max_only(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(10,), (100,)],
        max_bound=50,
    )
    assert outcome.passed is False
    assert outcome.failures == 1
    assert outcome.message == "1 row outside the allowed range (max 50)"
    assert outcome.samples == [{"v": 100}]


def test_in_range_both_bounds(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(-5,), (5,), (150,)],
        min_bound=0,
        max_bound=100,
    )
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == (
        "2 rows outside the allowed range (min 0, max 100)"
    )
    assert outcome.samples == [{"v": -5}, {"v": 150}]


def test_in_range_pass(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(0,), (50,), (100,)],
        min_bound=0,
        max_bound=100,
    )
    assert outcome.passed is True
    assert outcome.failures == 0
    assert outcome.message == "all values in t.v are in range"
    assert outcome.samples == []


def test_in_range_date_today_passes_today(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (d TEXT)",
        [("2026-12-20",), ("2026-12-27",)],
        max_bound="today",
        column="d",
        today="2026-12-27",
    )
    assert outcome.passed is True
    assert outcome.failures == 0


def test_in_range_date_today_fails_future(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (d TEXT)",
        [("2026-12-20",), ("2026-12-28",)],
        max_bound="today",
        column="d",
        today="2026-12-27",
    )
    assert outcome.passed is False
    assert outcome.failures == 1
    assert outcome.message == (
        "1 row outside the allowed range (max 2026-12-27)"
    )
    assert outcome.samples == [{"d": "2026-12-28"}]


def test_in_range_date_bounds(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (d TEXT)",
        [("2025-12-31",), ("2026-06-01",)],
        min_bound="2026-01-01",
        max_bound="2026-12-31",
        column="d",
    )
    assert outcome.failures == 1
    assert outcome.message == (
        "1 row outside the allowed range "
        "(min 2026-01-01, max 2026-12-31)"
    )
    assert outcome.samples == [{"d": "2025-12-31"}]


def test_in_range_null_skipped_by_default(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(None,), (5,)],
        min_bound=0,
    )
    assert outcome.passed is True
    assert outcome.failures == 0


def test_in_range_allow_null_false_counts_nulls(tmp_path):
    outcome = run_in_range(
        tmp_path,
        "CREATE TABLE t (v INTEGER)",
        [(None,), (5,), (200,)],
        max_bound=100,
        allow_null=False,
    )
    assert outcome.passed is False
    assert outcome.failures == 2
    assert outcome.message == "2 rows outside the allowed range (max 100)"
    assert outcome.samples == [{"v": None}, {"v": 200}]


def test_in_range_config_errors(tmp_path):
    cases = [
        ("", "'min' or 'max' is required"),
        (
            'min = "2026-01-01"\nmax = 10',
            "min and max must both be numbers or both be dates",
        ),
        ("min = 5\nmax = 1", "'min' must not be greater than 'max'"),
        (
            'min = "2026-02-30"',
            "'min' must be a number, an ISO date (YYYY-MM-DD), or 'today'",
        ),
        ("min = nan", "'min' must be a finite number"),
        ("min = inf", "'min' must be a finite number"),
        (
            "min = true",
            "'min' must be a number, an ISO date (YYYY-MM-DD), or 'today'",
        ),
        (
            'min = 0\nallow_null = "yes"',
            "'allow_null' must be true or false",
        ),
    ]
    for extra, expected in cases:
        body = (
            'schema_version = 1\n\n[[checks]]\nname = "ir"\n'
            'type = "in_range"\ntable = "t"\ncolumn = "v"\n'
        )
        if extra:
            body += extra + "\n"
        path = write_rules(tmp_path, body, name="case.toml")
        with pytest.raises(ConfigError) as excinfo:
            load_rules_file(path)
        assert excinfo.value.messages == [f'check #1 ("ir"): {expected}']
