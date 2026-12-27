## Goal
Let the engine and the rules ask which tables, views, and columns exist, without extra SQL in rule code.

## Spec
Sections 8.4 and 18.4.

## Tasks
- [ ] Add to `Database`:
  - `list_tables() -> list[str]`: `SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name`, then drop names where `name.startswith("sqlite_")` in Python. Do NOT use `LIKE 'sqlite_%'`: `_` is a wildcard in LIKE and would hide a user table named `sqliteXusers`.
  - `table_columns(table: str) -> list[str] | None`: `SELECT name FROM pragma_table_info(?)` with the table name as a bound parameter; `None` when the result is empty.
  - `has_table(name) -> bool` and `has_column(table, column) -> bool`: case-insensitive comparisons on `.lower()`; `has_column` returns `False` when the table is missing.
- [ ] All introspection queries must work with the authorizer from #7 installed (this is why `SQLITE_PRAGMA` allows `table_info` and `table_xinfo`).
- [ ] Tests in `tests/test_security.py`: introspection works on a database with the authorizer installed; views are listed; a user table named `sqliteXusers` is NOT hidden (only names starting with `sqlite_` are dropped); `table_columns` returns column names in table order; `table_columns` returns `None` for an unknown table; `has_table` and `has_column` ignore case.

## Done when
- The tests above pass.

## Notes
The engine caches `list_tables()` and `table_columns()` results for one run (#20). Do not cache inside `Database`.