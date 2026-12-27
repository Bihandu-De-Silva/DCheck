## Goal
Add the `row_count` rule type: a table must have between min and max rows.

## Spec
Sections 10.0, 10.6, 10.9, 18.2 case #18, 18.3.

## Tasks
- [ ] `src/dcheck/rules/row_count.py`: class `RowCountRule(Rule)` with `@register`:
  - `type = "row_count"`, `summary = "Table must have between min and max rows."`, `fields = frozenset({"min", "max"})`.
  - `validate(raw)`: at least one of `min`/`max` (`'min' or 'max' is required`); each a non-negative int, not bool (`'<key>' must be an integer`, `'<key>' must not be negative`); both present and `min > max` -> `'min' must not be greater than 'max'`.
  - `targets(check)`: `[(check.table, None)]`.
  - `run(db, check, ctx)`: `n = SELECT COUNT(*) FROM {T}`. Pass when (`min is None or n >= min`) and (`max is None or n <= max`). `failures` is ALWAYS `None`; samples ALWAYS `[]`.
  - Expectation text: `at least {min}`, `at most {max}`, or `between {min} and {max}`.
  - Messages: pass `table {t} has {n} rows`; fail `table {t} has {n} rows; expected {expectation}`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass with min only, max only, both; fail below min and above max; `failures is None`; samples empty; exact messages; config case Section 18.2 #18.

## Done when
- The tests pass.