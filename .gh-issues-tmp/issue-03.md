## Goal
Give every rule type one small interface and one registry, so a new rule needs only one file and one import.

## Spec
Sections 7.6, 7.7, 13.4.

## Tasks
- [ ] `src/dcheck/rules/base.py`:
  - `RULES: dict[str, type[Rule]] = {}`.
  - `class Rule(ABC)` with class attributes `type: ClassVar[str]`, `summary: ClassVar[str]`, `fields: ClassVar[frozenset[str]]`; abstract classmethod `validate(cls, raw: dict) -> dict`; classmethod `targets(cls, check: CheckDef) -> list[tuple[str, str | None]]` with default `[(check.table, None)]` when `check.table` is set, else `[]`; abstract method `run(self, db, check: CheckDef, ctx: RunContext) -> RuleOutcome`.
  - `register(cls)` decorator: adds `cls` to `RULES[cls.type]`; raises `ValueError` on an empty/duplicate type; returns `cls`.
  - `get_rule(rule_type: str) -> type[Rule]`: returns the class, raises `KeyError` when unknown.
- [ ] `src/dcheck/rules/__init__.py`: exports `Rule`, `RULES`, `register`, `get_rule` and imports each rule module (the import list grows with #10 to #17).
- [ ] Tests in `tests/test_rules.py`: registering a dummy rule adds it to `RULES`; duplicate registration raises `ValueError`; `get_rule` returns the class and raises `KeyError` for an unknown type; the default `targets` returns `[(table, None)]` or `[]`.

## Done when
- The tests above pass.
- `from dcheck.rules import Rule, RULES, register, get_rule` works.