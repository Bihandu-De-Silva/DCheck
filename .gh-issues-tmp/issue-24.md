## Goal
Finish `tests/test_security.py` so every Section 14 control has a `test_sec_` test, and prove the controls hold through the full CLI.

## Spec
Sections 14, 18.4.

## Tasks
- [ ] `test_sec_3_value_binding`: `accepted_values = ["x') OR 1=1 --"]` behaves as a plain string.
- [ ] `test_sec_3_identifier_rejected`: `table = "orders; DROP TABLE orders"` fails validation.
- [ ] `test_sec_4_forbidden_imports`: read every `.py` file under `src/dcheck/` and assert none of `eval(`, `exec(`, `pickle`, `importlib`, `subprocess`, `os.system`, `socket`, `urllib`, `http.client`, `requests` appears.
- [ ] `test_sec_5_no_network`: monkeypatch `socket.socket.connect` and `socket.create_connection` to raise; run the example rules (`examples/dcheck.toml` against the seeded example database from #25 and #26) in-process; assert the normal result (exit 1) and that the monkeypatch was never triggered. This test needs #25 and #26, so close #24 after #26.
- [ ] `test_sec_6_timeout_custom_sql`: a `custom_sql` check with an infinite recursive CTE and `timeout_seconds = 1` gives status `error`, `error_kind = "timeout"`, and the run finishes in under 3 seconds.
- [ ] `test_sec_6_timeout_regex`: run `regex_match` under `db.time_limit(0.000001)` and expect `QueryTimeout`.
- [ ] `test_sec_2_custom_sql_write_is_error_status`: `sql = "INSERT INTO ..."` fails validation; `sql = "SELECT 1; DROP TABLE orders"` runs and gives status `error`, `invalid_sql`, exit 2, database unchanged.
- [ ] `test_sec_7_limits`: validation boundary tests for every limit in SEC-7 (`sample_limit`, `max_value_length`, `values`, `pattern`, `sql`, `columns`, message cap 500).
- [ ] `test_sec_8_control_chars_escaped`: a value with `\x1b[31m` and `\x07` shows as printable `\x1B...` text in text and JSON output; no raw escape byte; `out.isascii()`.
- [ ] `test_sec_9_only_requested_file_written`: folder listing unchanged after `run`; only the `--output` file appears when requested.
- [ ] `test_sec_10_minimal_dependencies`: parse `pyproject.toml` with `tomllib` and assert `project.dependencies == ["click>=8.1,<9"]`.
- [ ] `test_sec_11_init_does_not_touch_other_files`: `init` adds only the new rules file to the folder; other files stay unchanged.
- [ ] `test_sec_12_no_traceback`: a rule raising `RuntimeError("boom")` -> other checks still run; `error_kind == "internal_error"`, message starts `internal error: RuntimeError: boom`; CLI stderr has no `Traceback`.

## Done when
- `pytest -q tests/test_security.py` passes.
- Every SEC test name starts with `test_sec_`, and every row of the Section 14 table maps to at least one such test (SEC-6 covers `test_sec_6_timeout_database` from #9 plus the two tests above; SEC-10 and SEC-11 have the tests above).
- Small database-layer unit tests from #7, #8, #9 may keep other names.