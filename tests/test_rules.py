"""Tests for rule types. Issue #3 starts this file with registry tests."""

from typing import Any

import pytest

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
