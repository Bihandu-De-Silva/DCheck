## Goal
Ship the example rules file from the spec and prove the whole tool against the example database.

## Spec
Sections 17.2, 17.3, Appendix A, Appendix B, 18.2 case #1, 18.7.

## Tasks
- [ ] Create `examples/dcheck.toml` with the EXACT content of Appendix A (11 checks, settings 30 / 3 / 60, check 10 `severity = "warning"`, check 11 `description = "A shipped order must have a positive total."`).
- [ ] Tests in `tests/test_config.py` (Section 18.2 case #1): loading Appendix A gives 11 checks, default settings, check #10 severity `warning`, check #11 description text.
- [ ] Test in `tests/test_cli.py`: copy `examples/seed.py` into `tmp_path` and run the copy with `subprocess` (it writes `shop.db` next to itself, never into `examples/`), then run `dcheck run --db <tmp_path>/shop.db --rules examples/dcheck.toml --format json`:
  - exit code 1; JSON parses.
  - `summary == {"total": 11, "passed": 4, "failed": 6, "warnings": 1, "errors": 0}`.
  - Every check's `status`, `failures`, `message`, and `samples` equal the Section 17.3 table (date fields compared with the run date `T` and `T+7`).
  - Text run contains `PASS`, `FAIL`, and `Summary: 4 passed, 6 failed, 1 warning, 0 errors in `.

## Done when
- The tests pass; the example run reproduces Section 17.3 exactly.