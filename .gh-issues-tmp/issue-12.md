## Goal
Add the `accepted_values` rule type: every value must be in a fixed list.

## Spec
Sections 10.0, 10.3, 10.9, 14 (SEC-3, SEC-7), 18.2 case #14, 18.3.

## Tasks
- [ ] `src/dcheck/rules/accepted_values.py`: class `AcceptedValuesRule(Rule)` with `@register`:
  - `type = "accepted_values"`, `summary = "Column values must be in a fixed list."`, `fields = frozenset({"column", "values", "allow_null"})`.
  - `validate(raw)`: `column` identifier; `values` required array, 1..500 items. Errors: `'values' must be an array`, `'values' must contain at least one item`, `'values' must contain at most 500 items`, `'values' must contain only strings, numbers, or booleans`, `'values' must contain only finite numbers` (reject `nan` and `inf` with `math.isfinite`). `allow_null` optional bool (default True); error `'allow_null' must be true or false`.
  - `targets(check)`: `[(check.table, column)]`.
  - Condition text: `{C} IS NOT NULL AND {C} NOT IN (?,?,...)` when `allow_null` is true; `({C} IS NULL OR {C} NOT IN (?,?,...))` when false. Placeholders are generated per value (never text values).
  - Count: `SELECT COUNT(*) FROM {T} WHERE {cond}`, params = `values`. Samples: `SELECT {C} FROM {T} WHERE {cond} ORDER BY {C} LIMIT ?`, params = `values + [ctx.sample_limit]` (the values are bound AGAIN for the samples query).
  - Messages: pass `all values in {t}.{c} are accepted`; fail `{p(F, "row")} not in the accepted list`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass; fail; NULL skipped by default; `allow_null = false` counts NULL rows and samples include `None`; numeric and boolean values (bools bind as 0/1); a value such as `"x') OR 1=1 --"` behaves as a plain literal; config cases Section 18.2 #14 and #23.

## Done when
- The tests pass.

## Notes
All values must stay bound parameters. Only the validated identifier is quoted (SEC-3).