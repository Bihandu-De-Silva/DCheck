## Goal
Add the `in_range` rule type: numbers or ISO dates must fall inside min/max bounds. This is also how "no dates in the future" is written (`max = "today"`).

## Spec
Sections 10.0, 10.4, 10.9, 18.2 case #15, 18.3.

## Tasks
- [ ] `src/dcheck/rules/in_range.py`: class `InRangeRule(Rule)` with `@register`:
  - `type = "in_range"`, `summary = "Numbers or ISO dates must fall inside min/max bounds."`, `fields = frozenset({"column", "min", "max", "allow_null"})`.
  - `validate(raw)`: `column` identifier; at least one of `min`/`max` (`'min' or 'max' is required`); each bound is int/float (not bool, must be finite: `'<key>' must be a finite number`) or a string that is `today` or matches `^\d{4}-\d{2}-\d{2}$` and passes `datetime.date.fromisoformat` (otherwise `'<key>' must be a number, an ISO date (YYYY-MM-DD), or 'today'`); numeric and text bounds may not mix (`min and max must both be numbers or both be dates`); numeric `min > max` -> `'min' must not be greater than 'max'`; `allow_null` bool (default True).
  - `targets(check)`: `[(check.table, column)]`.
  - Resolution inside `run`: a bound `"today"` becomes `ctx.today` (UTC `YYYY-MM-DD`, fixed for the run). Keep the order: min part `{C} < ?`, then max part `{C} > ?`, joined by ` OR `; params in the same order.
  - Condition text: allow_null -> `{C} IS NOT NULL AND ({outside})`; else `({C} IS NULL OR {outside})`.
  - Count: `SELECT COUNT(*) FROM {T} WHERE {cond}`, params = resolved bounds. Samples: `SELECT {C} FROM {T} WHERE {cond} ORDER BY {C} LIMIT ?`, params = resolved bounds + `[ctx.sample_limit]`.
  - Messages: pass `all values in {t}.{c} are in range`; fail `{p(F, "row")} outside the allowed range ({bounds})`; `{bounds}` is `min <resolved>` and/or `max <resolved>` joined by `, `, with `today` shown as the resolved date (e.g. `min 0`, `max 2026-12-27`).
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: min only, max only, both; numeric bounds; date bounds with `today` (passes for `today`, fails for `today + 1 day`, using the `today=` hook of `run_checks` or a `RunContext`); `allow_null` default and false; exact fail message bound text; config cases Section 18.2 #15.

## Done when
- The tests pass.