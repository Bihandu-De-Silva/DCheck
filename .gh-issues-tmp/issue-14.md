## Goal
Add the `foreign_key` rule type: every value must exist in another table's column.

## Spec
Sections 10.0, 10.5, 10.9, 18.3.

## Tasks
- [ ] `src/dcheck/rules/foreign_key.py`: class `ForeignKeyRule(Rule)` with `@register`:
  - `type = "foreign_key"`, `summary = "Every value must exist in another table's column."`, `fields = frozenset({"column", "ref_table", "ref_column"})`.
  - `validate(raw)`: all three keys required, strings, valid identifiers (identifier message per key).
  - `targets(check)`: `[(check.table, column), (check.params["ref_table"], check.params["ref_column"])]` (preflight checks both tables and both columns).
  - NULL child values are always ignored.
  - Count: `SELECT COUNT(*) FROM {T} AS child WHERE child.{C} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {RT} AS parent WHERE parent.{RC} = child.{C})`. `failures` = child rows with a missing parent.
  - Samples: `SELECT DISTINCT child.{C} FROM {T} AS child WHERE child.{C} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {RT} AS parent WHERE parent.{RC} = child.{C}) ORDER BY 1 LIMIT ?` (distinct values; failure count still counts rows).
  - Messages: pass `all values in {t}.{c} exist in {rt}.{rc}`; fail `1 row has {t}.{c} values missing from {rt}.{rc}` when F == 1, else `{F} rows have {t}.{c} values missing from {rt}.{rc}`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass; fail; NULL child ignored; duplicate orphan values give distinct samples but the failure count counts rows; self-reference (`ref_table == table`) works; a view as `ref_table` works.

## Done when
- The tests pass; the message matches Section 10.5 (including `has` for 1 row and `have` for more).