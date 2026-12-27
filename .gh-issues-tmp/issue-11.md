## Goal
Add the `unique` rule type: one column, or a set of columns, must not repeat.

## Spec
Sections 10.0, 10.2, 10.9, 18.2 case #16, 18.3.

## Tasks
- [ ] `src/dcheck/rules/unique.py`: class `UniqueRule(Rule)` with `@register`:
  - `type = "unique"`, `summary = "Column (or column set) must not repeat."`, `fields = frozenset({"column", "columns"})`.
  - `validate(raw)`: exactly one of `column` or `columns`; if both or neither: `exactly one of 'column' or 'columns' is required`. `column`: string identifier. `columns`: array of 2..10 unique identifier strings with the messages `'columns' must be an array`, `'columns' must contain at least 2 items`, `'columns' must contain at most 10 items`, `'columns' must not contain duplicates`, and the identifier message for bad items. Normalized params: `{"columns": [...]}`.
  - `targets(check)`: `[(check.table, c) for c in columns]`.
  - `run(db, check, ctx)`: rows where ANY key column is NULL are skipped. Count query:
    `SELECT COUNT(*) AS duplicate_groups, COALESCE(SUM(cnt), 0) AS failing_rows FROM (SELECT COUNT(*) AS cnt FROM {T} WHERE {nonnull} GROUP BY {cols} HAVING COUNT(*) > 1)`
    where `{nonnull}` is `"c" IS NOT NULL AND ...` and `{cols}` is the quoted key list.
  - `failures` = `failing_rows` (rows whose key appears more than once); `groups` = `duplicate_groups`; pass when `groups == 0`.
  - Samples: `SELECT {cols}, COUNT(*) AS occurrences FROM {T} WHERE {nonnull} GROUP BY {cols} HAVING COUNT(*) > 1 ORDER BY occurrences DESC, {cols} LIMIT ?`. Sample dicts use key column names plus `occurrences`; if a key column is named `occurrences`, `Database.rows` renames the later duplicate to `occurrences_2` (do not raise).
  - Messages: pass `no duplicates in {t}.{cols}` (names joined by `, `); fail `{p(F, "row")} share {p(groups, "duplicate value")} in {t}.{cols}`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: single column pass and fail; composite key of 2 columns; NULL keys skipped; two duplicate groups with different counts (check `failures`, the message group count, and the samples order: higher `occurrences` first); key column literally named `occurrences` yields keys `occurrences` and `occurrences_2`; config validation cases from Section 18.2 #16.

## Done when
- The tests pass; messages and samples match Section 10.2 exactly.