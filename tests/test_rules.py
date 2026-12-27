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
