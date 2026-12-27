## Goal
Add the `regex_match` rule type: text values must match a Python regular expression, checked by streaming rows (constant memory, no SQL function registration).

## Spec
Sections 10.0, 10.7, 10.9, 14 (SEC-6, SEC-7), 18.2 case #17, 18.3.

## Tasks
- [ ] `src/dcheck/rules/regex_match.py`: class `RegexMatchRule(Rule)` with `@register`:
  - `type = "regex_match"`, `summary = "Text values must match a regular expression."`, `fields = frozenset({"column", "pattern", "mode", "allow_null"})`.
  - `validate(raw)`: `column` identifier (missing -> `missing required key 'column'`; bad -> the identifier message); `pattern` string of 1..500 chars (`'pattern' must be at most 500 characters`) that compiles with `re.compile` (on `re.error`: `'pattern' is not a valid regular expression: <error>`); `mode` is `full` (default) or `search` (`'mode' must be 'full' or 'search'`); `allow_null` bool (default True, `'allow_null' must be true or false`).
  - `targets(check)`: `[(check.table, column)]`.
  - `run`: compile the pattern once. If `allow_null` is false, count NULLs with `SELECT COUNT(*) FROM {T} WHERE {C} IS NULL`, add them to `failures`, and add one `{column: None}` sample first when `nulls > 0` and there is room. Then open `db.stream("SELECT {C} FROM {T} WHERE {C} IS NOT NULL")` and for each row value: if `db.time_exceeded()` raise `QueryTimeout`; convert to text (str as-is, bytes decoded UTF-8 with `errors="replace"`, other types `str(value)`); test `rx.fullmatch(text)` for `full`, `rx.search(text)` for `search`; on no match increment `failures` and append `{column: original_value}` (the value BEFORE conversion) while `len(samples) < ctx.sample_limit`.
  - Do not call `fetchall` on the stream cursor.
  - Messages: pass `all values in {t}.{c} match the pattern`; fail `1 row does not match the pattern` when F == 1, else `{F} rows do not match the pattern`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: full vs search; non-string values converted with `str()`; NULL skipped by default; `allow_null = false` adds the NULL count and a `None` sample first; pattern that matches nothing; samples in table scan order; config cases Section 18.2 #17.

## Done when
- The tests pass.