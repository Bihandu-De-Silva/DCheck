## Goal
Run every check in file order with preflight, deadlines, timing, clean error mapping, a summary, and an exit code.

## Spec
Sections 11.1 to 11.7, 18.5, 16.

## Tasks
- [ ] `src/dcheck/engine.py` with `run_checks(config, db, *, database, rules_file, samples=None, timeout=None, today=None) -> RunReport`:
  - `started_at` = UTC now formatted `YYYY-MM-DDTHH:MM:SSZ`; `today` default = UTC date `YYYY-MM-DD`; durations from `time.perf_counter`, `duration_ms = int(round(seconds * 1000))`.
  - Effective sample limit = `samples` if given else `config.settings.sample_limit`. Effective timeout per check = `check.timeout_seconds` else CLI `timeout` else `config.settings.timeout_seconds`.
  - `ctx = RunContext(today=today, sample_limit=effective_sample_limit)`.
  - For each check in file order:
    1. Start the check timer.
    2. Preflight `rule_cls.targets(check)` in order: missing table -> error status `missing_table`, message `table "{name}" not found in database`; missing column -> `missing_column`, message `column "{col}" not found in table "{table}"`. Cache `list_tables()` / `table_columns()` results for the run. Stop this check on the first problem.
    3. `with db.time_limit(limit): outcome = get_rule(check.type)().run(db, check, ctx)`.
    4. Exceptions, in this order: `QueryTimeout` -> error `timeout`, message `check timed out after {limit}s`; `sqlite3.Error` -> error `invalid_sql` (`invalid SQL: {msg}`) when `check.type == "custom_sql"`, else `db_error` (`database error: {msg}`); any other `Exception` -> error `internal_error`, message `internal error: {ExcTypeName}: {msg}` and CONTINUE with the next check. Error results have `failures=None`, `samples=[]`. Do not catch `KeyboardInterrupt`.
    5. Success: `status = "pass"` if `outcome.passed` else `"fail"`; `samples = sanitize_samples(outcome.samples, config.settings.max_value_length)` only for `fail`, else `[]`; `message = clean_message(outcome.message)`; `error_kind = None`.
    6. Stop the timer, set `duration_ms`.
  - Copy `severity`, `description`, `table` into each `CheckResult`. Return `RunReport` (its `summary` and `exit_code` properties come from #2).
- [ ] Tests in `tests/test_engine.py`: results in file order; summary counts; exit codes (all pass -> 0; warning failure -> 0; error-severity failure -> 1; error result -> 2, also when it is on a warning check); timeout precedence check > CLI > settings; `samples=0` override hides samples; missing table and missing column give the right `error_kind` and other checks still run; case-insensitive table/column names accepted; views accepted; `today=` hook reaches rule bounds; passing checks have `samples == []`; durations are ints >= 0; `started_at` matches `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`; a `custom_sql` write attempt (`SELECT 1; DROP TABLE orders`) gives `invalid_sql` and leaves the file unchanged; an injected rule that raises `RuntimeError("boom")` gives `internal_error` and the other checks still run.

## Done when
- All `tests/test_engine.py` tests pass.