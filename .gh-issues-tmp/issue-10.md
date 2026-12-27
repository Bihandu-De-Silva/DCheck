## Goal
Add the `not_null` rule type: the column must not contain NULL.

## Spec
Sections 10.0, 10.1, 10.9, 18.2 case #9, 18.3.

## Tasks
- [ ] `src/dcheck/rules/not_null.py`: class `NotNullRule(Rule)` decorated with `@register`:
  - `type = "not_null"`, `summary = "Column must not contain NULL."`, `fields = frozenset()`.
  - `validate(raw)`: `column` missing -> `missing required key 'column'`; not a string -> `'column' must be a string`; not a valid identifier (`is_identifier`) -> `'column' must be a valid identifier (letters, digits, underscore; must not start with a digit)`. Returns `{"column": col}`.
  - `targets(check)`: `[(check.table, check.params["column"])]`.
  - `run(db, check, ctx)`: count with `SELECT COUNT(*) FROM {T} WHERE {C} IS NULL`; if count > 0 and `ctx.sample_limit > 0`, samples with `SELECT {C} FROM {T} WHERE {C} IS NULL ORDER BY {C} LIMIT ?` bound with `ctx.sample_limit`. `{T} = q(table)`, `{C} = q(column)`.
  - Messages: pass `no NULL values in {t}.{c}`; fail `{p(F, "row")} with NULL in {t}.{c}` (helper `p(n, word)` gives `1 row` / `2 rows`).
  - Return `RuleOutcome(passed, failures, message, samples)`; `samples` is a list of dicts `{"<column>": value}`.
- [ ] Add the module import to `src/dcheck/rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass case; fail case with exact `failures`, exact message and exact samples; empty table passes with `failures == 0`; a column with only NULL fails with all rows; config validation (Section 18.2 case #9): a check without `column` reports `missing required key 'column'` with the `check #1 ("<name>"):` prefix; a bad identifier reports `'column' must be a valid identifier ...`.

## Done when
- The tests pass; the message and sample text match Section 10.1 exactly.