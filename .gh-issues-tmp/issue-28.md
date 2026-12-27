## Goal
Prove the release is complete against the definition of done and fix any gap.

## Spec
Sections 20 and 22.

## Tasks
- [ ] Run every row of the Section 20 table from the repo root with the virtual environment active and record the observed output:
  1. `pip install -e ".[dev]"`
  2. `python -m compileall -q src examples`
  3. `pytest -q` (all pass, 0 skipped, under 30 s)
  4. `python examples/seed.py --force`
  5. `dcheck validate --rules examples/dcheck.toml` -> `OK: 11 checks`
  6. `dcheck rules` -> 8 lines, alphabetical
  7. `dcheck run --db examples/shop.db --rules examples/dcheck.toml` -> text report, summary `Summary: 4 passed, 6 failed, 1 warning, 0 errors in ... s`, exit 1
  8. JSON run -> strict JSON, summary from Section 17.3, exit 1 (delete the temp file after)
  9. `dcheck run --db missing.db --rules examples/dcheck.toml` -> `ERROR: database file not found: missing.db`, exit 2, `missing.db` not created
  10. `git status` -> no `examples/shop.db`, no `.venv`, no caches
- [ ] Check Section 6 layout: no source file exists that the layout does not list (except caches).
- [ ] Check Section 14: every row has an implementation and a `test_sec_` test.
- [ ] Check Section 22: no extra options, rule types, settings, output fields, or dependencies (runtime dependency must be `click` only).
- [ ] Fix any gap you find, then re-run the failed row only.

## Done when
- All 10 rows give the expected result.
- The Section 22 check finds no violation.

## Notes
If you must deviate from the spec, record it under README "Decisions". Do not change the spec file.