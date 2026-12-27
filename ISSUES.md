# dcheck — GitHub issue plan

This file turns `DCHECK_SPEC.md` into GitHub labels, milestones, and 28 issues.

**How to use it**

1. Create the labels from Section 1 (GitHub: Issues → Labels → New label).
2. Create the milestones from Section 2 (GitHub: Issues → Milestones → New milestone).
3. Create the issues from top to bottom, in the order of this file. Each issue has a "Body" text inside a markdown fence: copy the text BETWEEN the fence lines (not the fence lines themselves) into the GitHub issue body. Copy the Milestone, Labels, and Depends on lines into the GitHub fields.
4. The numbers here (`#1` … `#28`) are the creation order. If you create them in this order, the GitHub numbers match the "Depends on" lines. If not, replace `#N` with the real issue number.
5. `DCHECK_SPEC.md` is the source of truth. Each issue names the spec sections it must follow. When an issue and the spec disagree, the spec wins.

**One line summary**

| | |
|---|---|
| Issues | 28 |
| Milestones | 7 (M0 … M6) |
| Labels | 16 |
| Spec | `DCHECK_SPEC.md` (repository root) |

---

## 1. Labels

Create these 16 labels. The color is a hex code. GitHub shows the color behind the label name.

| Label | Color | Description |
|---|---|---|
| `type: feature` | `#1D76DB` | New behavior or code |
| `type: tests` | `#0E8A16` | Test-only work |
| `type: docs` | `#0075CA` | Documentation |
| `type: chore` | `#FBCA04` | Setup, tooling, checks |
| `area: core` | `#C5DEF5` | Errors, data models, shared types |
| `area: config` | `#C5DEF5` | Rules file loading and validation |
| `area: database` | `#C5DEF5` | SQLite access layer |
| `area: rules` | `#C5DEF5` | Rule types and the rule registry |
| `area: engine` | `#C5DEF5` | Check runner |
| `area: report` | `#C5DEF5` | Text and JSON output |
| `area: cli` | `#C5DEF5` | Commands and options |
| `area: examples` | `#C5DEF5` | Example database, rules file, demo |
| `security` | `#B60205` | Meets or tests a Section 14 security control |
| `priority: high` | `#D93F0B` | Blocks other issues or a core control |
| `priority: medium` | `#FBCA04` | Needed for the release, not blocking |
| `good first issue` | `#7057FF` | Small, clear, few dependencies |

Label rules for this project:
- Each issue has exactly one `type:` label.
- Each issue has one `area:` label (none for the README and the final pass).
- Each issue has one `priority:` label.
- Add `security` to an issue when it implements or tests a Section 14 control.

---

## 2. Milestones

Create these 7 milestones in this order. The issue list of each milestone is fixed by the "Milestone" line in each issue.

| Milestone | Description | Issues |
|---|---|---|
| `M0 - Project setup` | Installable package and importable CLI. Covers WP-0 (spec Section 19). | #1 – #3 |
| `M1 - Rules file validation` | Read and validate the TOML rules file with clear messages. Covers WP-1 (spec Sections 9 and 18.2). | #4 – #6 |
| `M2 - Safe database layer` | Read-only SQLite access with the authorizer, introspection, and timeouts. Covers WP-2 (spec Sections 8, 14, 18.4). | #7 – #9 |
| `M3 - Rule types` | All 8 built-in rule types plus the rule-extension test. Covers WP-3 (spec Sections 10, 18.2, 18.3, 18.8). | #10 – #18 |
| `M4 - Engine and report` | Run checks, map errors, and render text and JSON reports. Covers WP-4 (spec Sections 11, 12, 18.5, 18.6). | #19 – #21 |
| `M5 - Command line` | All CLI commands and the remaining security tests. Covers WP-5 (spec Sections 13, 14, 18.4, 18.7). | #22 – #24 |
| `M6 - Examples, docs, release` | Example database and rules, README, and the definition-of-done pass. Covers WP-6 and WP-7 (spec Sections 17, 20, 21). | #25 – #28 |

Milestone rule: close milestone Mx only when every issue in it is closed and `pytest -q` passes.

---

## 3. Issue index

| # | Title | Milestone | Labels | Depends on |
|---|---|---|---|---|
| 1 | Project skeleton, packaging, and `dcheck --version` | M0 | type: chore, area: cli, priority: high | — |
| 2 | Errors and data models | M0 | type: feature, area: core, priority: high | — |
| 3 | Rule base class and registry | M0 | type: feature, area: rules, priority: high | #2 |
| 4 | Shared test helpers in `tests/conftest.py` | M1 | type: tests, area: config, priority: medium, good first issue | #1 |
| 5 | Load the rules file and validate top level and settings | M1 | type: feature, area: config, priority: high | #2, #3, #4 |
| 6 | Validate check entries and build `CheckDef` | M1 | type: feature, area: config, priority: high | #3, #4, #5 |
| 7 | Open the database read-only with the deny-by-default authorizer | M2 | type: feature, area: database, security, priority: high | #2 |
| 8 | Schema introspection helpers | M2 | type: feature, area: database, security, priority: medium | #7 |
| 9 | Query helpers, deadlines, and timeout mapping | M2 | type: feature, area: database, security, priority: high | #7 |
| 10 | `not_null` rule | M3 | type: feature, area: rules, priority: high | #4, #6, #7, #9 |
| 11 | `unique` rule | M3 | type: feature, area: rules, priority: high | #4, #6, #7, #9 |
| 12 | `accepted_values` rule | M3 | type: feature, area: rules, security, priority: high | #4, #6, #7, #9 |
| 13 | `in_range` rule | M3 | type: feature, area: rules, priority: high | #4, #6, #7, #9 |
| 14 | `foreign_key` rule | M3 | type: feature, area: rules, priority: high | #4, #6, #7, #9 |
| 15 | `row_count` rule | M3 | type: feature, area: rules, priority: medium | #4, #6, #7, #9 |
| 16 | `regex_match` rule | M3 | type: feature, area: rules, security, priority: high | #4, #6, #7, #9 |
| 17 | `custom_sql` rule | M3 | type: feature, area: rules, security, priority: high | #4, #6, #7, #9 |
| 18 | Rule-extension test with a new rule in one file | M3 | type: tests, area: rules, priority: medium | #6, #10 |
| 19 | Output sanitizing helpers and text renderer | M4 | type: feature, area: report, security, priority: high | #2 |
| 20 | Engine: ordered check runner, preflight, timeouts, error mapping | M4 | type: feature, area: engine, security, priority: high | #6, #8, #9, #10 – #17, #19 |
| 21 | JSON renderer | M4 | type: feature, area: report, priority: medium | #2, #19 |
| 22 | `run` command: options, colors, output file, exit codes | M5 | type: feature, area: cli, security, priority: high | #5, #6, #7, #20, #21 |
| 23 | `validate`, `rules`, and `init` commands | M5 | type: feature, area: cli, priority: high | #1, #6, #10 – #17 |
| 24 | Complete the security test suite | M5 | type: tests, security, priority: high | #17, #19, #22, #23, #25, #26 |
| 25 | Example seed script `examples/seed.py` | M6 | type: feature, area: examples, priority: medium, good first issue | — |
| 26 | Example rules file and example-run test | M6 | type: feature, area: examples, priority: medium | #5, #6, #10 – #17, #22, #25 |
| 27 | README | M6 | type: docs, priority: medium | #22, #23, #25, #26 |
| 28 | Final acceptance pass: definition of done | M6 | type: chore, priority: high | all |

---

## 4. Issues

### #1 — Project skeleton, packaging, and `dcheck --version`

- **Milestone:** M0 - Project setup
- **Labels:** `type: chore`, `area: cli`, `priority: high`
- **Depends on:** none

**Body**

```markdown
## Goal
Create the installable Python package `dcheck` and a CLI entry point that answers `--version` and `--help`.

## Spec
Sections 4, 5, 6, 13.1, Appendix C, WP-0.

## Tasks
- [ ] Create `pyproject.toml` exactly as in Appendix C: name `dcheck`, version `0.1.0`, `requires-python = ">=3.11"`, runtime dependency `click>=8.1,<9`, dev dependency `pytest>=8,<9`, console script `dcheck = "dcheck.cli:main"`, setuptools `src` layout, pytest `testpaths = ["tests"]`.
- [ ] Create `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.egg-info/`, `dist/`, `build/`, `examples/shop.db`.
- [ ] Create `src/dcheck/__init__.py` with only `__version__ = "0.1.0"`.
- [ ] Create `src/dcheck/__main__.py` that calls `main()` from `.cli`.
- [ ] Create `src/dcheck/cli.py` with the click group `main`: root help lists the commands `run`, `validate`, `rules`, `init` with the one-line texts in Section 13.1, the epilog examples, and `--version` that prints `dcheck 0.1.0`. To show the four commands before their code exists, either register placeholder click commands (help text only) or build the command list in the help from a fixed table; #22 and #23 replace them with the real commands.
- [ ] Running `dcheck` with no subcommand prints the root help to stdout and exits 0. Use `@click.group(invoke_without_command=True)` and print help plus `ctx.exit(0)` in the callback, because the click default exits with 2.
- [ ] Create the empty `tests/` folder.

## Done when
- `python -m venv .venv`, activate, `pip install -e ".[dev]"` succeeds (Windows: `.venv\Scripts\activate`).
- `dcheck --version` prints `dcheck 0.1.0`, exit 0.
- `python -m dcheck --version` prints `dcheck 0.1.0`, exit 0.
- `dcheck` with no arguments prints help to stdout, exit 0.
- `pytest -q` runs.

## Out of scope
Do not implement the commands yet. They arrive in #22 and #23.
```

---

### #2 — Errors and data models

- **Milestone:** M0 - Project setup
- **Labels:** `type: feature`, `area: core`, `priority: high`
- **Depends on:** none

**Body**

```markdown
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
```

---

### #3 — Rule base class and registry

- **Milestone:** M0 - Project setup
- **Labels:** `type: feature`, `area: rules`, `priority: high`
- **Depends on:** #2

**Body**

```markdown
## Goal
Give every rule type one small interface and one registry, so a new rule needs only one file and one import.

## Spec
Sections 7.6, 7.7, 13.4.

## Tasks
- [ ] `src/dcheck/rules/base.py`:
  - `RULES: dict[str, type[Rule]] = {}`.
  - `class Rule(ABC)` with class attributes `type: ClassVar[str]`, `summary: ClassVar[str]`, `fields: ClassVar[frozenset[str]]`; abstract classmethod `validate(cls, raw: dict) -> dict`; classmethod `targets(cls, check: CheckDef) -> list[tuple[str, str | None]]` with default `[(check.table, None)]` when `check.table` is set, else `[]`; abstract method `run(self, db, check: CheckDef, ctx: RunContext) -> RuleOutcome`.
  - `register(cls)` decorator: adds `cls` to `RULES[cls.type]`; raises `ValueError` on an empty/duplicate type; returns `cls`.
  - `get_rule(rule_type: str) -> type[Rule]`: returns the class, raises `KeyError` when unknown.
- [ ] `src/dcheck/rules/__init__.py`: exports `Rule`, `RULES`, `register`, `get_rule` and imports each rule module (the import list grows with #10 to #17).
- [ ] Tests in `tests/test_rules.py`: registering a dummy rule adds it to `RULES`; duplicate registration raises `ValueError`; `get_rule` returns the class and raises `KeyError` for an unknown type; the default `targets` returns `[(table, None)]` or `[]`.

## Done when
- The tests above pass.
- `from dcheck.rules import Rule, RULES, register, get_rule` works.
```

---

### #4 — Shared test helpers in `tests/conftest.py`

- **Milestone:** M1 - Rules file validation
- **Labels:** `type: tests`, `area: config`, `priority: medium`, `good first issue`
- **Depends on:** #1

**Body**

```markdown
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
```

---

### #5 — Load the rules file and validate top level and settings

- **Milestone:** M1 - Rules file validation
- **Labels:** `type: feature`, `area: config`, `priority: high`
- **Depends on:** #2, #3, #4

**Body**

```markdown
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
```

---

### #6 — Validate check entries and build `CheckDef`

- **Milestone:** M1 - Rules file validation
- **Labels:** `type: feature`, `area: config`, `priority: high`
- **Depends on:** #3, #4, #5

**Body**

```markdown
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
```

---

### #7 — Open the database read-only with the deny-by-default authorizer

- **Milestone:** M2 - Safe database layer
- **Labels:** `type: feature`, `area: database`, `security`, `priority: high`
- **Depends on:** #2

**Body**

```markdown
## Goal
Open a SQLite database so the tool can read it and can never change it, and add the identifier helpers.

## Spec
Sections 8.1, 8.2, 8.3, 14 (SEC-1, SEC-2), 18.4.

## Tasks
- [ ] Identifier helpers at module level in `src/dcheck/database.py`:
  - `IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")`, `is_identifier(name) -> bool` (False for non-strings), `q(name) -> str` (raises `ValueError` on a bad name; returns the name wrapped in double quotes).
- [ ] `class Database` in `src/dcheck/database.py`:
  - `__init__(self, path: str)`: follow Section 8.2 steps 1 to 4 exactly.
    1. Missing path -> `DatabaseOpenError(f"database file not found: {path}")`; not a file -> `DatabaseOpenError(f"database path is not a file: {path}")`.
    2. WAL check: read the first 20 bytes; bytes 18 and 19 equal to 2 mean WAL mode. URI = `p.resolve().as_uri() + "?mode=ro"`; append `"&immutable=1"` only when it is WAL mode AND the file `<db path>-wal` does not exist. Connect with `sqlite3.connect(uri, uri=True, timeout=5.0, isolation_level=None)`.
    3. Install the authorizer with `conn.set_authorizer(...)` (Section 8.3).
    4. Verify SQLite with `SELECT count(*) FROM sqlite_master`; on `sqlite3.Error` close and raise `DatabaseOpenError(f"cannot open database: {e}")`.
  - `conn` attribute (the `sqlite3.Connection`; only tests and `database.py` may use it, DB-9), `path` attribute, `close()` method.
  - Authorizer callback `(action, arg1, arg2, dbname, source) -> int`: allow `SQLITE_SELECT`, `SQLITE_READ`, `SQLITE_RECURSIVE`; allow `SQLITE_FUNCTION` unless `(arg2 or "").lower()` is in `{"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer"}`; allow `SQLITE_PRAGMA` only when `(arg1 or "").lower()` is `"table_info"` or `"table_xinfo"`; return `SQLITE_DENY` for everything else. Never raise (DB-6). If `sqlite3.SQLITE_RECURSIVE` is missing, raise `DatabaseOpenError("SQLite library is too old")`.
- [ ] Tests in `tests/test_security.py` (names start with `test_sec_`):
  - `test_sec_1_db_unchanged`: sha256 of the database file before and after opening, querying, closing.
  - `test_sec_1_missing_db_not_created`: `DatabaseOpenError`; the file still does not exist.
  - `test_sec_1_wal_no_sidecars`: create a WAL database (`PRAGMA journal_mode=WAL`, create a table, insert, close cleanly), assert the folder holds only the database file; open, read, close; assert the folder still holds only the database file.
  - `test_sec_2_writes_blocked_parametrized`: on a fixture database that has at least one index (`CREATE INDEX ix_x ON t(x)`), run each statement through `db.conn.execute(...)` and expect `sqlite3.Error`: `INSERT INTO ...`, `UPDATE ...`, `DELETE FROM ...`, `DROP TABLE ...`, `CREATE TABLE ...`, `ALTER TABLE ...`, `ATTACH DATABASE ':memory:' AS m`, `DETACH`, `REINDEX ix_x`, `VACUUM`, `PRAGMA writable_schema=ON`, `BEGIN`, `load_extension('x')`.
  - `test_sec_2_select_and_recursive_work`: `SELECT 1` and a `WITH RECURSIVE` query succeed.
  - `test_identifiers`: `is_identifier` and `q` accept and reject the examples in Section 8.1, including `orders; DROP TABLE orders` and names with a quote.

## Done when
- All tests above pass.
- Opening a missing file never creates it.

## Notes
A non-WAL file opened with `mode=ro` creates no sidecar files. Do not add a plain `PRAGMA busy_timeout` in setup; `timeout=5.0` handles it.
```

---

### #8 — Schema introspection helpers

- **Milestone:** M2 - Safe database layer
- **Labels:** `type: feature`, `area: database`, `security`, `priority: medium`
- **Depends on:** #7

**Body**

```markdown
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
```

---

### #9 — Query helpers, deadlines, and timeout mapping

- **Milestone:** M2 - Safe database layer
- **Labels:** `type: feature`, `area: database`, `security`, `priority: high`
- **Depends on:** #7

**Body**

```markdown
## Goal
Give rules safe query helpers and make every SQLite call obey a hard deadline.

## Spec
Sections 8.5, 14 (SEC-6, SEC-7), 18.4.

## Tasks
- [ ] Add to `Database`:
  - `time_limit(seconds: float)`: context manager. On enter, set `deadline = time.monotonic() + seconds` and install `conn.set_progress_handler(handler, 1000)` where `handler()` returns `1` when `time.monotonic() >= deadline`, else `0`. On exit, clear the handler and the deadline (also on exceptions).
  - `time_exceeded() -> bool`: True only while a deadline is active and passed; False when no deadline is active.
  - `scalar(sql, params=()) -> Any`: first column of the first row, or `None` when there is no row.
  - `rows(sql, params=()) -> list[dict[str, Any]]`: dicts keyed by `cursor.description` names, deduplicated with `dedupe_names(names)` (keep the first name; later duplicates get `_2`, `_3`, ... until unique; input `a, a, a_2` becomes `a, a_2, a_2_2`). No key is dropped.
  - `stream(sql, params=()) -> Iterator`: returns the cursor for row-by-row iteration (used by `regex_match`).
  - Timeout mapping in `scalar`, `rows`, `stream` and cursor iteration: a `sqlite3.OperationalError` with message `interrupted` while `time_exceeded()` is True raises `QueryTimeout`; any other `sqlite3.Error` is re-raised unchanged.
  - Internals accept float limits (tests pass tiny values such as `0.000001`).
- [ ] Tests in `tests/test_security.py`:
  - `test_dedupe_names`: `[a, a]` -> `[a, a_2]`; `[a, a, a_2]` -> `[a, a_2, a_2_2]`; no duplicates unchanged.
  - `rows` returns dicts with the right keys and values; `scalar` returns `None` for an empty result; `stream` yields tuples.
  - `test_sec_6_timeout_database`: `with db.time_limit(1): db.scalar("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c")` raises `QueryTimeout` and finishes in under 3 seconds.
  - `time_exceeded()` is False outside `time_limit` and after the block exits.
  - A tiny float limit (`0.000001`) on a recursive query raises `QueryTimeout`.

## Done when
- The tests above pass.
- After a timeout, later queries on the same connection still work (the handler is cleared).
```

---

### #10 — `not_null` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `not_null` rule type: the column must not contain NULL.

## Spec
Sections 10.0, 10.1, 10.9, 18.2 case #9, 18.3.

## Tasks
- [ ] `src/dcheck/rules/not_null.py`: class `NotNullRule(Rule)` decorated with `@register`:
  - `type = "not_null"`, `summary = "Column must not contain NULL."`, `fields = frozenset()`.
  - `validate(raw)`: `column` missing -> `missing required key 'column'`; not a string -> `'column' must be a string`; not a valid identifier (`is_identifier`) -> `'column' must be a valid identifier (letters, digits, underscore; must not start with a digit)`. Returns `{"column": col}`.
  - `targets(check)`: `[(check.table, check.params["column"])]`.
  - `run(db, check, ctx)`: count with `SELECT COUNT(*) FROM {T} WHERE {C} IS NULL`; if count > 0 and `ctx.sample_limit > 0`, samples with `SELECT {C} FROM {T} WHERE {C} IS NULL ORDER BY {C} LIMIT ?` bound with `ctx.sample_limit`. `{T} = q(table)`, `{C} = q(column)`.
  - Messages: pass `no NULL values in {t}.{c}`; fail `{p(F, "row")} with NULL in {t}.{c}` (helper `p(n, word)` gives `1 row` / `2 rows`).
  - Return `RuleOutcome(passed, failures, message, samples)`; `samples` is a list of dicts `{"<column>": value}`.
- [ ] Add the module import to `src/dcheck/rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass case; fail case with exact `failures`, exact message and exact samples; empty table passes with `failures == 0`; a column with only NULL fails with all rows; config validation (Section 18.2 case #9): a check without `column` reports `missing required key 'column'` with the `check #1 ("<name>"):` prefix; a bad identifier reports `'column' must be a valid identifier ...`.

## Done when
- The tests pass; the message and sample text match Section 10.1 exactly.
```

---

### #11 — `unique` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `unique` rule type: one column, or a set of columns, must not repeat.

## Spec
Sections 10.0, 10.2, 10.9, 18.2 case #16, 18.3.

## Tasks
- [ ] `src/dcheck/rules/unique.py`: class `UniqueRule(Rule)` with `@register`:
  - `type = "unique"`, `summary = "Column (or column set) must not repeat."`, `fields = frozenset({"column", "columns"})`.
  - `validate(raw)`: exactly one of `column` or `columns`; if both or neither: `exactly one of 'column' or 'columns' is required`. `column`: string identifier. `columns`: array of 2..10 unique identifier strings with the messages `'columns' must be an array`, `'columns' must contain at least 2 items`, `'columns' must contain at most 10 items`, `'columns' must not contain duplicates`, and the identifier message for bad items. Normalized params: `{"columns": [...]}`.
  - `targets(check)`: `[(check.table, c) for c in columns]`.
  - `run(db, check, ctx)`: rows where ANY key column is NULL are skipped. Count query:
    `SELECT COUNT(*) AS duplicate_groups, COALESCE(SUM(cnt), 0) AS failing_rows FROM (SELECT COUNT(*) AS cnt FROM {T} WHERE {nonnull} GROUP BY {cols} HAVING COUNT(*) > 1)`
    where `{nonnull}` is `"c" IS NOT NULL AND ...` and `{cols}` is the quoted key list.
  - `failures` = `failing_rows` (rows whose key appears more than once); `groups` = `duplicate_groups`; pass when `groups == 0`.
  - Samples: `SELECT {cols}, COUNT(*) AS occurrences FROM {T} WHERE {nonnull} GROUP BY {cols} HAVING COUNT(*) > 1 ORDER BY occurrences DESC, {cols} LIMIT ?`. Sample dicts use key column names plus `occurrences`; if a key column is named `occurrences`, `Database.rows` renames the later duplicate to `occurrences_2` (do not raise).
  - Messages: pass `no duplicates in {t}.{cols}` (names joined by `, `); fail `{p(F, "row")} share {p(groups, "duplicate value")} in {t}.{cols}`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: single column pass and fail; composite key of 2 columns; NULL keys skipped; two duplicate groups with different counts (check `failures`, the message group count, and the samples order: higher `occurrences` first); key column literally named `occurrences` yields keys `occurrences` and `occurrences_2`; config validation cases from Section 18.2 #16.

## Done when
- The tests pass; messages and samples match Section 10.2 exactly.
```

---

### #12 — `accepted_values` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `security`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `accepted_values` rule type: every value must be in a fixed list.

## Spec
Sections 10.0, 10.3, 10.9, 14 (SEC-3, SEC-7), 18.2 case #14, 18.3.

## Tasks
- [ ] `src/dcheck/rules/accepted_values.py`: class `AcceptedValuesRule(Rule)` with `@register`:
  - `type = "accepted_values"`, `summary = "Column values must be in a fixed list."`, `fields = frozenset({"column", "values", "allow_null"})`.
  - `validate(raw)`: `column` identifier; `values` required array, 1..500 items. Errors: `'values' must be an array`, `'values' must contain at least one item`, `'values' must contain at most 500 items`, `'values' must contain only strings, numbers, or booleans`, `'values' must contain only finite numbers` (reject `nan` and `inf` with `math.isfinite`). `allow_null` optional bool (default True); error `'allow_null' must be true or false`.
  - `targets(check)`: `[(check.table, column)]`.
  - Condition text: `{C} IS NOT NULL AND {C} NOT IN (?,?,...)` when `allow_null` is true; `({C} IS NULL OR {C} NOT IN (?,?,...))` when false. Placeholders are generated per value (never text values).
  - Count: `SELECT COUNT(*) FROM {T} WHERE {cond}`, params = `values`. Samples: `SELECT {C} FROM {T} WHERE {cond} ORDER BY {C} LIMIT ?`, params = `values + [ctx.sample_limit]` (the values are bound AGAIN for the samples query).
  - Messages: pass `all values in {t}.{c} are accepted`; fail `{p(F, "row")} not in the accepted list`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass; fail; NULL skipped by default; `allow_null = false` counts NULL rows and samples include `None`; numeric and boolean values (bools bind as 0/1); a value such as `"x') OR 1=1 --"` behaves as a plain literal; config cases Section 18.2 #14 and #23.

## Done when
- The tests pass.

## Notes
All values must stay bound parameters. Only the validated identifier is quoted (SEC-3).
```

---

### #13 — `in_range` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `in_range` rule type: numbers or ISO dates must fall inside min/max bounds. This is also how "no dates in the future" is written (`max = "today"`).

## Spec
Sections 10.0, 10.4, 10.9, 18.2 case #15, 18.3.

## Tasks
- [ ] `src/dcheck/rules/in_range.py`: class `InRangeRule(Rule)` with `@register`:
  - `type = "in_range"`, `summary = "Numbers or ISO dates must fall inside min/max bounds."`, `fields = frozenset({"column", "min", "max", "allow_null"})`.
  - `validate(raw)`: `column` identifier; at least one of `min`/`max` (`'min' or 'max' is required`); each bound is int/float (not bool, must be finite: `'<key>' must be a finite number`) or a string that is `today` or matches `^\d{4}-\d{2}-\d{2}$` and passes `datetime.date.fromisoformat` (otherwise `'<key>' must be a number, an ISO date (YYYY-MM-DD), or 'today'`); numeric and text bounds may not mix (`min and max must both be numbers or both be dates`); numeric `min > max` -> `'min' must not be greater than 'max'`; `allow_null` bool (default True).
  - `targets(check)`: `[(check.table, column)]`.
  - Resolution inside `run`: a bound `"today"` becomes `ctx.today` (UTC `YYYY-MM-DD`, fixed for the run). Keep the order: min part `{C} < ?`, then max part `{C} > ?`, joined by ` OR `; params in the same order.
  - Condition text: allow_null -> `{C} IS NOT NULL AND ({outside})`; else `({C} IS NULL OR {outside})`.
  - Count: `SELECT COUNT(*) FROM {T} WHERE {cond}`, params = resolved bounds. Samples: `SELECT {C} FROM {T} WHERE {cond} ORDER BY {C} LIMIT ?`, params = resolved bounds + `[ctx.sample_limit]`.
  - Messages: pass `all values in {t}.{c} are in range`; fail `{p(F, "row")} outside the allowed range ({bounds})`; `{bounds}` is `min <resolved>` and/or `max <resolved>` joined by `, `, with `today` shown as the resolved date (e.g. `min 0`, `max 2026-12-27`).
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: min only, max only, both; numeric bounds; date bounds with `today` (passes for `today`, fails for `today + 1 day`, using the `today=` hook of `run_checks` or a `RunContext`); `allow_null` default and false; exact fail message bound text; config cases Section 18.2 #15.

## Done when
- The tests pass.
```

---

### #14 — `foreign_key` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `foreign_key` rule type: every value must exist in another table's column.

## Spec
Sections 10.0, 10.5, 10.9, 18.3.

## Tasks
- [ ] `src/dcheck/rules/foreign_key.py`: class `ForeignKeyRule(Rule)` with `@register`:
  - `type = "foreign_key"`, `summary = "Every value must exist in another table's column."`, `fields = frozenset({"column", "ref_table", "ref_column"})`.
  - `validate(raw)`: all three keys required, strings, valid identifiers (identifier message per key).
  - `targets(check)`: `[(check.table, column), (check.params["ref_table"], check.params["ref_column"])]` (preflight checks both tables and both columns).
  - NULL child values are always ignored.
  - Count: `SELECT COUNT(*) FROM {T} AS child WHERE child.{C} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {RT} AS parent WHERE parent.{RC} = child.{C})`. `failures` = child rows with a missing parent.
  - Samples: `SELECT DISTINCT child.{C} FROM {T} AS child WHERE child.{C} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {RT} AS parent WHERE parent.{RC} = child.{C}) ORDER BY 1 LIMIT ?` (distinct values; failure count still counts rows).
  - Messages: pass `all values in {t}.{c} exist in {rt}.{rc}`; fail `1 row has {t}.{c} values missing from {rt}.{rc}` when F == 1, else `{F} rows have {t}.{c} values missing from {rt}.{rc}`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass; fail; NULL child ignored; duplicate orphan values give distinct samples but the failure count counts rows; self-reference (`ref_table == table`) works; a view as `ref_table` works.

## Done when
- The tests pass; the message matches Section 10.5 (including `has` for 1 row and `have` for more).
```

---

### #15 — `row_count` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `priority: medium`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `row_count` rule type: a table must have between min and max rows.

## Spec
Sections 10.0, 10.6, 10.9, 18.2 case #18, 18.3.

## Tasks
- [ ] `src/dcheck/rules/row_count.py`: class `RowCountRule(Rule)` with `@register`:
  - `type = "row_count"`, `summary = "Table must have between min and max rows."`, `fields = frozenset({"min", "max"})`.
  - `validate(raw)`: at least one of `min`/`max` (`'min' or 'max' is required`); each a non-negative int, not bool (`'<key>' must be an integer`, `'<key>' must not be negative`); both present and `min > max` -> `'min' must not be greater than 'max'`.
  - `targets(check)`: `[(check.table, None)]`.
  - `run(db, check, ctx)`: `n = SELECT COUNT(*) FROM {T}`. Pass when (`min is None or n >= min`) and (`max is None or n <= max`). `failures` is ALWAYS `None`; samples ALWAYS `[]`.
  - Expectation text: `at least {min}`, `at most {max}`, or `between {min} and {max}`.
  - Messages: pass `table {t} has {n} rows`; fail `table {t} has {n} rows; expected {expectation}`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: pass with min only, max only, both; fail below min and above max; `failures is None`; samples empty; exact messages; config case Section 18.2 #18.

## Done when
- The tests pass.
```

---

### #16 — `regex_match` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `security`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `regex_match` rule type: text values must match a Python regular expression, checked by streaming rows (constant memory, no SQL function registration).

## Spec
Sections 10.0, 10.7, 10.9, 14 (SEC-6, SEC-7), 18.2 case #17, 18.3.

## Tasks
- [ ] `src/dcheck/rules/regex_match.py`: class `RegexMatchRule(Rule)` with `@register`:
  - `type = "regex_match"`, `summary = "Text values must match a regular expression."`, `fields = frozenset({"column", "pattern", "mode", "allow_null"})`.
  - `validate(raw)`: `column` identifier (missing -> `missing required key 'column'`; bad -> the identifier message); `pattern` string of 1..500 chars (`'pattern' must be at most 500 characters`) that compiles with `re.compile` (on `re.error`: `'pattern' is not a valid regular expression: <error>`); `mode` is `full` (default) or `search` (`'mode' must be 'full' or 'search'`); `allow_null` bool (default True, `'allow_null' must be true or false`).
  - `targets(check)`: `[(check.table, column)]`.
  - `run`: compile the pattern once. If `allow_null` is false, count NULLs with `SELECT COUNT(*) FROM {T} WHERE {C} IS NULL`, add them to `failures`, and add one `{column: None}` sample first when `nulls > 0` and there is room. Then open `db.stream("SELECT {C} FROM {T} WHERE {C} IS NOT NULL")` and for each row value: if `db.time_exceeded()` raise `QueryTimeout`; convert to text (str as-is, bytes decoded UTF-8 with `errors="replace"`, other types `str(value)`); test `rx.fullmatch(text)` for `full`, `rx.search(text)` for `search`; on no match increment `failures` and append `{column: original_value}` (the value BEFORE conversion) while `len(samples) < ctx.sample_limit`.
  - Do not call `fetchall` on the stream cursor.
  - Messages: pass `all values in {t}.{c} match the pattern`; fail `1 row does not match the pattern` when F == 1, else `{F} rows do not match the pattern`.
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: full vs search; non-string values converted with `str()`; NULL skipped by default; `allow_null = false` adds the NULL count and a `None` sample first; pattern that matches nothing; samples in table scan order; config cases Section 18.2 #17.

## Done when
- The tests pass.
```

---

### #17 — `custom_sql` rule

- **Milestone:** M3 - Rule types
- **Labels:** `type: feature`, `area: rules`, `security`, `priority: high`
- **Depends on:** #4, #6, #7, #9

**Body**

```markdown
## Goal
Add the `custom_sql` rule type: the user writes one SELECT query; each returned row is a failure.

## Spec
Sections 10.0, 10.8, 10.9, 18.2 case #19, 18.3.

## Tasks
- [ ] `src/dcheck/rules/custom_sql.py`: class `CustomSqlRule(Rule)` with `@register`:
  - `type = "custom_sql"`, `summary = "Your own SELECT query. Each returned row is a failure."`, `fields = frozenset({"sql"})`. No `table` key (config handles that).
  - `validate(raw)`: `sql` is a string; normalize: `s = sql.strip()`; if `s.endswith(";")` remove that one character and strip again; empty -> `'sql' must not be empty`; longer than 10000 chars -> `'sql' must be at most 10000 characters`; `re.match(r"(?i)^(select|with)\b", s)` must match (do NOT write `^(?i)`, it fails to compile in Python) else `'sql' must start with SELECT or WITH`. Normalized params `{"sql": s}`. Leading SQL comments are rejected.
  - `targets(check)`: `[]` (no preflight).
  - `run`: count with `SELECT COUNT(*) FROM (` + newline + `s` + newline + `) AS _dcheck` (the newlines keep a trailing `-- comment` from swallowing the closing parenthesis). If count > 0 and `ctx.sample_limit > 0`, samples with `SELECT * FROM (` + newline + `s` + newline + `) AS _dcheck LIMIT ?` bound with `ctx.sample_limit`. Samples come from `db.rows(...)` so keys are the query's column names with `dedupe_names` applied.
  - Messages: pass `query returned no rows`; fail `query returned {p(F, "row")}`.
  - Let `sqlite3.Error` propagate; the engine maps it to `error_kind = "invalid_sql"` (#20).
- [ ] Add the module import to `rules/__init__.py`.
- [ ] Tests in `tests/test_rules.py`: `SELECT` returning rows and returning none; `WITH ... SELECT`; trailing `;` handled; `ORDER BY ... LIMIT` inside the user SQL works; duplicate column names are deduplicated (`_2`); config cases Section 18.2 #19.

## Done when
- The tests pass.
```

---

### #18 — Rule-extension test with a new rule in one file

- **Milestone:** M3 - Rule types
- **Labels:** `type: tests`, `area: rules`, `priority: medium`
- **Depends on:** #6, #10

**Body**

```markdown
## Goal
Prove the extension contract from Section 7.7: a new rule type needs one file and one import, with no other code changes.

## Spec
Sections 7.6, 7.7, 18.8, Appendix D.

## Tasks
- [ ] Add `tests/test_rules.py::test_add_rule_few_lines`:
  - Define the `lowercase` rule (Appendix D) inside the test file (for example a subclass of `Rule` with `type`, `summary`, `fields`, `validate`, `targets`, `run`). Do NOT add it to `src/`.
  - Register it in a temporary copy of the registry (monkeypatch `RULES` or pass the class directly), run its `validate` and `run` against a tiny temp database with a mixed-case value, and assert the failure count, message, and samples.
- [ ] Keep the test readable in under 40 lines of test code.

## Done when
- `pytest -q tests/test_rules.py -k test_add_rule_few_lines` passes.
- No change to `src/dcheck/rules/__init__.py` was needed for the test rule.
```

---

### #19 — Output sanitizing helpers and text renderer

- **Milestone:** M4 - Engine and report
- **Labels:** `type: feature`, `area: report`, `security`, `priority: high`
- **Depends on:** #2

**Body**

```markdown
## Goal
Make database values safe to print, then render the human-readable text report.

## Spec
Sections 12.1, 12.2, 12.4, 14 (SEC-8), 18.6.

## Tasks
- [ ] `src/dcheck/report.py` helpers:
  - `clean_text(text)`: replace each character with code point below 32, or 127..159 inclusive, with the 4-character escape `\xNN` (uppercase hex, e.g. `\x1B`). Other characters stay unchanged.
  - `ascii_safe(text)`: apply `clean_text`, then replace code points above 126 with `\uXXXX` (up to 0xFFFF) or `\UXXXXXXXX`. Result is pure ASCII.
  - `clean_message(text)`: collapse every whitespace run to one space, strip, apply `clean_text`, cap at 500 characters with `...`.
  - `sanitize_samples(samples, max_value_length) -> list[dict]`: new dicts in the same order; per value: `None` -> `None`; `bool`/`int`/finite `float` -> unchanged; non-finite float -> string `"Infinity"`, `"-Infinity"`, `"NaN"`; `str` -> `clean_text` then truncate; `bytes` -> `"<blob N bytes>"`; anything else -> `clean_text(str(v))` then truncate. Truncate: if longer than `max_value_length`, return `s[:max_value_length - 3] + "..."`.
  - `render_text(report, *, color=False, quiet=False) -> str`: follow Section 12.2 line by line.
    - Output is ASCII only: apply `ascii_safe` to the two header paths, each message, each sample key, and each formatted sample value.
    - Colors only when `color=True`: use `click.style` on the status tokens (PASS green; FAIL red for `error`, yellow for `warning`; ERROR red). Never change the tokens.
    - Steps: header + blank line (omitted in quiet); header row `Status  Check  Severity  Message`; result rows (quiet: only non-pass); column widths `w1 = max(len("Status"), max token len)`, `w2 = max(len("Check"), max name len)`, `w3 = max(len("Severity"), max severity len)` over SHOWN rows; two spaces between cells; first three cells left-justified and padded; message last, not padded; each line right-stripped.
    - Sample block under fail/error rows that have samples: line `    samples:` then one line per sample: 6 spaces + `key = value` pairs joined by `, ` in dict order. Sample value text: str -> `json.dumps(value, ensure_ascii=True)`; `None` -> `NULL`; anything else `str(value)`.
    - Quiet with no rows to show: omit the table header row.
    - Print one blank line ONLY if a table line was printed. Then `Summary: {passed} passed, {failed} failed, {warnings} {warning_word}, {errors} errors in {seconds} s` with `warning` / `warnings` and `seconds = f"{report.duration_ms / 1000:.2f}"`. The summary is always printed and is the first line when nothing else was printed. Output ends with exactly one newline.
- [ ] Tests in `tests/test_report.py`: exact full-string comparisons for a small hand-built report (pass row, fail row with samples, error row); quiet mode (with rows and with nothing to show, no leading blank line); summary wording (`1 warning` vs `2 warnings`); string sample `"Jos\u00e9"` stays ASCII; `NULL`; truncation (100-char string at limit 60 -> 57 chars + `...`; limit 10 -> exactly 10); non-finite floats become `"Infinity"`; blob -> `"<blob 3 bytes>"`; control characters become `\x1B`; `clean_message` collapses newlines and caps at 500; `ascii_safe` escapes non-ASCII in a header path.

## Done when
- All tests in `tests/test_report.py` for the text renderer pass.
- `render_text(...).isascii()` is True for every test input.

## Notes
The engine (#20) calls `sanitize_samples` and `clean_message` from this module. Keep those helpers pure (no printing, no I/O).
```

---

### #20 — Engine: ordered check runner, preflight, timeouts, error mapping

- **Milestone:** M4 - Engine and report
- **Labels:** `type: feature`, `area: engine`, `security`, `priority: high`
- **Depends on:** #6, #8, #9, #10 – #17, #19

**Body**

```markdown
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
```

---

### #21 — JSON renderer

- **Milestone:** M4 - Engine and report
- **Labels:** `type: feature`, `area: report`, `priority: medium`
- **Depends on:** #2, #19

**Body**

```markdown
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
```

---

### #22 — `run` command: options, colors, output file, exit codes

- **Milestone:** M5 - Command line
- **Labels:** `type: feature`, `area: cli`, `security`, `priority: high`
- **Depends on:** #5, #6, #7, #20, #21

**Body**

```markdown
## Goal
Wire the engine and the report renderers to the `dcheck run` command with the exact options, messages, and exit codes.

## Spec
Sections 13.2, 16, 9.4, 18.7, 15.

## Tasks
- [ ] `dcheck run` options exactly as in the Section 13.2 table: `--db PATH` (required), `--rules PATH` (required), `--format text|json` (default `text`), `--samples N` (`IntRange(0, 20)`), `--timeout S` (`IntRange(1, 600)`), `--output PATH`, `--no-color`, `--quiet`. Every option has the one-line help text from the table.
- [ ] Strict order: (1) load rules -> problems printed per Section 9.4, exit 2; (2) open database -> `ERROR: {message}` to stderr, exit 2; (3) `run_checks(...)`, close the database in `finally`; (4) render; (5) deliver and exit with `report.exit_code`.
- [ ] Rules problems on stderr: `ERROR: invalid rules file: {path}` then one `  - {msg}` line per message; `RulesFileError`: `ERROR: {message}`. Nothing on stdout; exit 2.
- [ ] Color decision (stdout text only): put the rule in a small pure helper `use_color(no_color: bool, env, isatty: bool) -> bool` that returns `(not no_color) and ("NO_COLOR" not in env) and isatty`; the command calls it with `os.environ` and `sys.stdout.isatty()`. `--output` files and JSON always render with `color=False`.
- [ ] Delivery: no `--output` -> report to stdout with `click.echo(rendered, nl=False, color=use_color)`; with `--output` -> write UTF-8 with `newline="\n"`, print `Report written to {path}` to stdout; write failure -> stderr `ERROR: cannot write report to {path}: {reason}`, exit 2.
- [ ] `KeyboardInterrupt` anywhere -> stderr `Interrupted.`, exit 130.
- [ ] Tests in `tests/test_cli.py`: `--help` lists all 8 options; all-pass rules -> exit 0 with summary `Summary: {N} passed, 0 failed, 0 warnings, 0 errors in `; warning-only failure -> exit 0 and text contains `1 warning`; missing DB -> stderr `ERROR: database file not found: ` exit 2; missing rules -> `ERROR: rules file not found: ` exit 2; invalid rules -> `  - ` list on stderr, stdout empty, exit 2; `--format xml` -> usage error exit 2; `--samples 0` -> no `samples:` line in text; `--quiet` -> no PASS lines, summary present, exit unchanged; `--quiet --format json` -> full JSON; `--output report.json --format json` -> stdout `Report written to {path}`, file parses, no ANSI codes; `--output` to a missing folder -> `ERROR: cannot write report to ` exit 2; `--no-color` and `NO_COLOR=1` -> no `\x1b` in stdout; unit tests for `use_color` cover the combinations of `no_color`, `NO_COLOR` in env, and `isatty`; `render_text(report, color=True)` contains `\x1b[` and `color=False` does not; `dcheck --version` prints `dcheck 0.1.0` exit 0; `dcheck` with no arguments prints help on stdout exit 0; `--db` and `--rules` paths with spaces work; a rules file naming a missing table -> `ERROR` row in the report, other checks shown, exit 2.

## Done when
- All listed tests pass.
```

---

### #23 — `validate`, `rules`, and `init` commands

- **Milestone:** M5 - Command line
- **Labels:** `type: feature`, `area: cli`, `priority: high`
- **Depends on:** #1, #6, #10 – #17

**Body**

```markdown
## Goal
Add the three small commands that make the tool easy to learn and easy to check before a run.

## Spec
Sections 13.1, 13.3, 13.4, 13.5, 18.7.

## Tasks
- [ ] `dcheck validate --rules PATH` (required): success -> stdout `OK: {n} check` / `OK: {n} checks` (1 check is singular), exit 0. Problems -> same stderr format as #22, exit 2. No database access.
- [ ] `dcheck rules`: stdout, exit 0:
  - line `Built-in rule types (8):`, blank line, then 8 lines sorted by type name, each `  {type left-justified to 16}  {summary}`; summaries come from the `summary` attribute of each rule class and must be the exact strings in Section 13.4.
- [ ] `dcheck init [--path PATH] [--force]` (default path `dcheck.toml`): if the file exists without `--force` -> stderr `ERROR: {path} already exists (use --force to overwrite)`, exit 2. Write the template: Appendix A content with these three comment lines first: (1) `# dcheck rules file. schema_version must stay the first key.` (2) `# Rule reference: run ` followed by one backtick character, then `dcheck rules`, then one backtick character, then ` or see README.md.` (3) `# Validate without a database: dcheck validate --rules <this file>`. Success -> stdout `Created {path}`, exit 0. `OSError` -> stderr `ERROR: cannot write {path}: {reason}`, exit 2.
- [ ] Tests in `tests/test_cli.py`: `validate` valid (Appendix A content or the built-in template) -> `OK: 11 checks` exit 0; `validate` invalid -> exit 2; `OK: 1 check` for a one-check file; `rules` exact 8 lines in alphabetical order with the Section 13.4 summaries; `init` -> file created, `Created dcheck.toml`; second `init` -> exit 2 with message; `init --force` -> exit 0; the created file passes `validate` with `OK: 11 checks`; `init --path missing/dir/x.toml` -> `ERROR: cannot write ` exit 2.

## Done when
- All listed tests pass.
```

---

### #24 — Complete the security test suite

- **Milestone:** M5 - Command line
- **Labels:** `type: tests`, `security`, `priority: high`
- **Depends on:** #17, #19, #22, #23, #25, #26

**Body**

```markdown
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
```

---

### #25 — Example seed script `examples/seed.py`

- **Milestone:** M6 - Examples, docs, release
- **Labels:** `type: feature`, `area: examples`, `priority: medium`, `good first issue`
- **Depends on:** none

**Body**

```markdown
## Goal
Provide a small script that builds the demo SQLite database used by every example and screenshot.

## Spec
Section 17.1.

## Tasks
- [ ] `examples/seed.py`, standard library only (runs as `python examples/seed.py [--force]` from any working directory).
- [ ] DB path = `Path(__file__).resolve().with_name("shop.db")`. If it exists without `--force`: stderr `examples/shop.db already exists (use --force to rebuild)`, exit 1. With `--force`: delete it first.
- [ ] Schema exactly as in Section 17.1 (`customers`, `orders`).
- [ ] Rows exactly as in the Section 17.1 tables: 5 customers, 9 orders; `customer_id = 99` on order 7; `total` inserted as REAL (-10.00 on order 6, 0.00 on order 9); `coupon_code` NULL where shown; `T` = `datetime.now(timezone.utc).date()` and all dates are ISO text relative to `T` (order 8 is `T + 7 days`, the rest are past dates).
- [ ] One transaction, commit, close. Print `Created {absolute path} (5 customers, 9 orders)`, exit 0.

## Done when
- `python examples/seed.py --force` prints the line above and creates `examples/shop.db`.
- A second run without `--force` prints the stderr message and exits 1.
- A quick check in `sqlite3` shows 5 customers, 9 orders, one duplicate email, one `pendig` status, one negative total, one orphan customer_id, one future date, one coupon `ab-1`.

## Notes
`examples/shop.db` is generated and git-ignored. Do not commit it.
```

---

### #26 — Example rules file and example-run test

- **Milestone:** M6 - Examples, docs, release
- **Labels:** `type: feature`, `area: examples`, `priority: medium`
- **Depends on:** #5, #6, #10 – #17, #22, #25

**Body**

```markdown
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
```

---

### #27 — README

- **Milestone:** M6 - Examples, docs, release
- **Labels:** `type: docs`, `priority: medium`
- **Depends on:** #22, #23, #25, #26

**Body**

```markdown
## Goal
Write the user guide so a visitor can understand, install, and try the tool in a few minutes.

## Spec
Section 21. Also Section 15 for the tone (clear, direct, no hype).

## Tasks
- [ ] `README.md`, at most 200 lines, with these sections in this order: (1) title and one line: `dcheck — data-quality checks for SQLite databases. Read-only, rules in TOML.`; (2) What it does: 3 bullets; (3) Quick start: install, seed, validate, run, plus the Windows/POSIX activate note; (4) Example output: short text block based on Appendix B; (5) Rule types: table with type, one-line summary, and a 3–4 line TOML snippet each (show `in_range` with `max = "today"`); (6) Rules file notes: `schema_version` first, `[settings]` keys, `dcheck validate`; (7) CLI reference: 4 commands, `run` options, exit code table 0/1/2/130; (8) Security: 5 bullets (read-only open, authorizer blocks writes, timeouts, no network, rules are data not code) plus truncated samples and escaped control characters; (9) Limits: SQLite only, rules file is trusted, one table per check, dates compared as ISO text (timestamps -> `custom_sql` with `datetime('now')`), NULL handling summary from Section 10.9, speed depends on the database's indexes; (10) Add a new rule: the Appendix D code plus the 2 registration lines; (11) Development: venv, `pip install -e ".[dev]"`, `pytest -q`, seed, example run; (12) Decisions: any choices made under Section 1 item 6 (empty list is fine).
- [ ] Do NOT add badges, screenshots, a license file, a changelog, CI config, or a contributing guide.
- [ ] Every command and message shown in the README must match the real tool output. Run each command before you paste it.

## Done when
- Each section is present in order; the file is at most 200 lines.
- Copy-paste of the Quick start block works on a clean checkout, in the order shown.
```

---

### #28 — Final acceptance pass: definition of done

- **Milestone:** M6 - Examples, docs, release
- **Labels:** `type: chore`, `priority: high`
- **Depends on:** all

**Body**

```markdown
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
```

---

## 5. Tracking tips

- Useful filters: `label:"good first issue"`, `label:security`, `label:"priority: high" is:open`, `milestone:"M3 - Rule types"`.
- An issue is done only when its "Done when" items are true and its tests pass. Do not close on code alone.
- Milestone order is the build order. Do not start an issue before its "Depends on" issues are closed, except #25 (the seed script is independent).
- The issue bodies refer to spec sections on purpose. When an agent works an issue, it must read those sections of `DCHECK_SPEC.md` first.
- After all 28 issues are closed, run #28's checklist once more on a fresh clone.

