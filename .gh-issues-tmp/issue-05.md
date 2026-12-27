## Goal
Read the TOML rules file, check the top level and `[settings]`, and report every problem in one clear list.

## Spec
Sections 9.1, 9.2 (message formats), 9.3, 18.2.

## Tasks
- [ ] `src/dcheck/config.py` with `load_rules_file(path: str) -> RulesConfig`:
  - Missing or non-file path -> `RulesFileError(f"rules file not found: {path}")`.
  - `tomllib.TOMLDecodeError` -> `RulesFileError(f"{path}: {message}")` (the tomllib message has line and column).
  - Parse with `tomllib.load` in binary mode (UTF-8).
- [ ] Top-level validation, collecting ALL problems:
  - `schema_version` required; integer; must equal 1. Messages: `top level: missing required key 'schema_version'`, `top level: unsupported schema_version 2 (expected 1)`.
  - `settings` optional table; unknown top-level keys reported as `top level: unknown key '<key>'` plus ` (did you mean '<alt>'?)` using `difflib.get_close_matches(key, allowed, n=1, cutoff=0.6)`.
  - `checks` required, must be an array of tables with at least one entry. Messages: `top level: missing required key 'checks'`, `top level: 'checks' must be an array of tables`, `top level: checks: must contain at least one check`.
- [ ] Settings validation with defaults 30 / 3 / 60 and ranges 1..600 / 0..20 / 10..200. Messages: `settings.<key>: must be an integer between <min> and <max> (got <value>)`; wrong type: `settings.<key>: must be an integer`.
- [ ] Bools are not integers (`type(x) is int`), per Section 9.1.
- [ ] Raise `ConfigError(messages)` at the end. Message order: top level, settings, then checks (checks are validated by #6; until then, return only after the top-level/settings pass).
- [ ] Tests in `tests/test_config.py`: Section 18.2 cases #3, #4, #5, #6, #13 (settings range errors), #21 (TOML syntax error mentions `line`), #22 (missing file), plus wrong-type errors for settings.

## Done when
- The listed tests pass.
- A valid file with only `schema_version = 1` and an empty settings table loads with all defaults applied.

## Notes
Do not print anything from `config.py`. The CLI prints `ConfigError.messages` (#22).