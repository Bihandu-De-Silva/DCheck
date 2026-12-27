## Goal
Give every test file the same small set of helpers, so tests are short and independent.

## Spec
Sections 18 and 18.1.

## Tasks
- [ ] `tests/conftest.py` with:
  - `make_db(tmp_path, tables) -> str`: `tables` maps table name -> `(create_sql, rows)`; creates a SQLite file with `sqlite3`, inserts the rows, commits, closes, returns the path as a string.
  - `write_rules(tmp_path, text, name="dcheck.toml") -> str`: writes UTF-8 TOML text and returns the path.
  - `run_cli(args, cwd=None) -> tuple[int, str, str]`: runs the click command with `click.testing.CliRunner` and returns `(exit_code, stdout, stderr)`.
  - `build_report(results, **overrides)` helper or fixture to build a `RunReport` by hand from a list of `CheckResult` (needed by #19 and #21).
- [ ] Every test uses its own database in `tmp_path`. No test depends on `examples/shop.db` (the one exception is the example test in #26).
- [ ] Tests must pass in any order, with no network, in under 30 seconds total.

## Done when
- The helpers exist and the tests added in #5 use them.
- No helper creates files outside `tmp_path`.

## Notes
This issue is a good first issue: it needs only the package skeleton from #1.