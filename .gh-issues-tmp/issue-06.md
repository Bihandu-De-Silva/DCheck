## Goal
Validate every `[[checks]]` entry, call the rule's own `validate()`, and turn each entry into a `CheckDef`.

## Spec
Sections 9.2, 9.3, 18.2.

## Tasks
- [ ] For each `[[checks]]` entry (1-based index), in this key order: `name`, `type`, `severity`, `description`, `timeout_seconds`, `table`, then rule-specific keys.
- [ ] Prefix rules (Section 9.2): a check with a valid name uses `check #<N> ("<name>"): <problem>`; a check whose `name` is missing, not a string, or fails the pattern uses `check #<N>: <problem>`.
- [ ] Common fields:
  - `name`: required string matching `^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$`; error `'name' must match ^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$`; duplicate names: the later check gets `duplicate check name`.
  - `type`: required string; unknown type: `unknown rule type '<type>'` plus did-you-mean against the rule type names.
  - `severity`: `error` (default) or `warning`; error `'severity' must be 'error' or 'warning'`.
  - `description`: optional string, at most 500 chars; errors `'description' must be a string`, `'description' must be at most 500 characters`.
  - `timeout_seconds`: optional int 1..600 (not bool); error `'timeout_seconds' must be between 1 and 600 (got <value>)`.
  - `table`: required identifier for every type except `custom_sql`; identifier message `'table' must be a valid identifier (letters, digits, underscore; must not start with a digit)`.
- [ ] Allowed keys = common keys + `table` (not for `custom_sql`) + `rule_cls.fields`. Report every extra key as `unknown key '<key>'` with did-you-mean against the allowed keys. If `type` is unknown, still report unknown keys against the common keys only.
- [ ] Call `rule_cls.validate(raw)` (raw is the full TOML table). On `ConfigError`, prefix each message with the check prefix and collect them.
- [ ] Build `CheckDef(index, name, type, severity, description, timeout_seconds, table, params)` from the normalized params.
- [ ] Validate the whole file even after errors; raise `ConfigError` with all messages. No partial `RulesConfig` is ever returned.
- [ ] Tests in `tests/test_config.py`: Section 18.2 cases #2 (minimal valid file: defaults applied, `timeout_seconds is None`, `description == ""`, `index == 1`), #7, #8, #9, #10, #11, #12, #20, and the check-level part of #13 (`timeout_seconds = 0` and `601`), plus: several errors in one file are all reported in file order; an unknown type skips rule-specific checks for that entry but other entries are still validated.

## Done when
- The listed tests pass.
- A valid multi-check file returns `RulesConfig` with `CheckDef.index` starting at 1 in file order.

## Notes
The rule-specific validation tests (Section 18.2 #14 to #19, #23) belong to the rule issues #10 to #17.