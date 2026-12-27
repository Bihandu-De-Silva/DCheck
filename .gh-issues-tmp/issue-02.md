## Goal
Add the shared exception classes and all dataclasses that the rest of the tool uses.

## Spec
Sections 7.4 and 7.5.

## Tasks
- [ ] `src/dcheck/errors.py`: `DcheckError(Exception)`, `RulesFileError(DcheckError)`, `ConfigError(DcheckError)` with `__init__(self, messages: list[str])` storing `self.messages`, `DatabaseOpenError(DcheckError)`, `QueryTimeout(DcheckError)`.
- [ ] `src/dcheck/models.py`, exactly these fields:
  - `Settings(timeout_seconds: int = 30, sample_limit: int = 3, max_value_length: int = 60)` (frozen).
  - `CheckDef(index, name, type, severity, description, timeout_seconds: int | None, table: str | None, params: dict)` (frozen). `index` is the 1-based position in the file.
  - `RulesConfig(settings: Settings, checks: list[CheckDef])`.
  - `RunContext(today: str, sample_limit: int)` (frozen).
  - `RuleOutcome(passed: bool, failures: int | None, message: str, samples: list[dict])` (mutable dataclass, used positionally).
  - `CheckResult(name, type, severity, description, table, status, failures, message, samples, error_kind, duration_ms)`.
  - `RunReport(database, rules_file, started_at, duration_ms, results)` with two properties:
    - `summary -> dict` with keys `total`, `passed`, `failed`, `warnings`, `errors` (counting rules in Section 11.6).
    - `exit_code -> int` (Section 11.5: any error result -> 2; else any failed error-severity result -> 1; else 0).
- [ ] `models.py` imports nothing from the package.
- [ ] Create `tests/test_engine.py` and add unit tests there for `RunReport.summary` and `RunReport.exit_code` (all pass -> 0; warning failure -> 0; error-severity failure -> 1; an error result plus a failure -> 2; an error result on a warning check -> 2). #20 adds the engine tests to the same file.

## Done when
- `python -m compileall -q src` passes.
- The unit tests pass.

## Notes
- `total == passed + failed + warnings + errors` must always hold.
- Do not add fields that Section 7.4 does not list.