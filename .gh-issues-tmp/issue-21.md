## Goal
Render the run report as strict, deterministic JSON for CI and agents.

## Spec
Sections 12.3, 15 (UX-8), 18.6.

## Tasks
- [ ] `render_json(report) -> str` in `src/dcheck/report.py`: `json.dumps(payload, indent=2, ensure_ascii=True) + "\n"`.
- [ ] Payload keys in this exact order:
  - `schema_version`: 1
  - `tool`: `{"name": "dcheck", "version": dcheck.__version__}`
  - `run`: `{"database": report.database, "rules_file": report.rules_file, "started_at": report.started_at, "duration_ms": report.duration_ms}` (paths exactly as given on the command line)
  - `summary`: `{"total", "passed", "failed", "warnings", "errors"}` from `report.summary`
  - `checks`: one object per result in order, with keys `name`, `type`, `severity`, `description`, `table`, `status`, `failures`, `message`, `samples`, `error_kind`, `duration_ms`
- [ ] Types: `table` string or null; `failures` int or null; `samples` array (never null); `error_kind` in `{timeout, missing_table, missing_column, invalid_sql, db_error, internal_error}` or null; `description` always a string.
- [ ] JSON is never colored and never quiet-filtered.
- [ ] Tests in `tests/test_report.py`: parse the output; assert exact key order with `list(obj.keys())` at every level; assert `schema_version == 1`; assert valid strict JSON with sample values `"Infinity"` (no bare `Infinity`/`NaN` from #19); assert sample keys and rows match the report.

## Done when
- The JSON tests pass.

## Notes
The example in Section 12.3 shortens whitespace for the document; the real layout is full `indent=2`.