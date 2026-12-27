## Goal
Add the `custom_sql` rule type: the user writes one SELECT query; each returned row is a failure.

## Spec
Sections 10.0, 10.8, 10.9, 18.2 case #19, 18.3.

## Tasks
- [ ] `src/dcheck/rules/custom_sql.py`: class `CustomSqlRule(Rule)` with `@register`:
  - `type = "custom_sql"`, `summary = "Your own SELECT query. Each returned row is a failure."`, `fields = frozenset({"sql"})`. No `table` key (config handles that).
  - `validate(raw)`: `sql` is a string; normalize: `s = sql.strip()`; if `s.endswith(";")` remove that one character and strip again; empty -> `'sql' must not be empty`; longer than 10000 chars -> `'sql' must be at most 10000 characters`; `re.match(r"(?i)^(select|with)\b", s)` must match (do NOT write `^(?i)`, it fails to compile in Python) else `'sql' must start with SELECT or WITH`. Normalized params `{"sql": s}`. Leading SQL comments are rejected.
  - `targets(check)`: `[]` (no preflight).
  - `run`: count with `SELECT COUNT(*) FROM (` + newline + `s` + newline + `) AS _dcheck` (the newlines keep a trailing `-- comment` from swallowing the closing parenthesis). If count > 0 and `ctx.sample_limit > 0`, samples with `SELECT * FROM (` + newline + `s` + newline + `) AS _dcheck LIMIT ?` bound with `ctx.sample_limit`. Samples come from `db.rows(...)` so keys are the query's column names with `dedupe_names` applied.
  - Messages: pass `query returned no rows`; fail `query returned {p(F, "row")}`.
  - Let `sqlite3.Error` propagate; the engine maps it to `error_kind = "invalid_sql"` (#20).
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: `SELECT` returning rows and returning none; `WITH ... SELECT`; trailing `;` handled; `ORDER BY ... LIMIT` inside the user SQL works; duplicate column names are deduplicated (`_2`); config cases Section 18.2 #19.

## Done when
- The tests pass.