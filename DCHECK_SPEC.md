# dcheck — Build Specification

**Version:** 1.0 (complete)
**Target release:** `dcheck 0.1.0`
**Audience:** coding agents and the project author

---

## 1. How to use this document

1. Read this whole file before you write code.
2. The repository root is the folder that contains this file. All paths are relative to it.
3. Build in the order of the work packages in Section 19.
4. Run the tests named in each work package before you move to the next one.
5. Implement exactly what this document says. Do not add features. Do not ask questions.
6. If a detail looks ambiguous, pick the simplest reading that matches the examples in Section 17 and Appendices A–D. Write the choice in `README.md` under "Decisions".
7. If a test and this document disagree, this document wins. Fix the test.

The document is the source of truth for names, flags, messages, exit codes, file formats, and behavior.

---

## 2. Overview

**dcheck** is a command-line tool. It runs data-quality checks on a SQLite database and prints a pass/fail report. Rules live in one TOML file. The tool opens the database read-only and never changes it.

The tool is for analysts, data engineers, and CI pipelines. A user writes rules such as:
- "column `orders.id` must not contain NULL",
- "column `customers.email` must be unique",
- "column `orders.order_date` must not be in the future",
- "every `orders.customer_id` must exist in `customers.id`".

### 2.1 Goals

- G-1: Run 8 built-in rule types against SQLite. List results in a clear report.
- G-2: Give machine-readable JSON output for CI and agents.
- G-3: Never modify the database. Never use the network.
- G-4: Make a new rule type easy to add (one file, one class).
- G-5: Validate the rules file before touching the database, with helpful error messages.
- G-6: Work on Windows, macOS, and Linux with Python 3.11 or newer.

### 2.2 Non-goals (do NOT build these)

- No database writes, migrations, or fixes. The tool only reports.
- No engines other than SQLite.
- No web UI, no server mode, no scheduling, no email/Slack alerts.
- No plugins loaded from outside the installed package (no entry points, no dynamic import).
- No authentication, no user accounts, no telemetry, no logging to files.
- No network access of any kind.
- No data profiling, no cleaning suggestions, no auto-fix.

### 2.3 Definition of success

`dcheck run --db examples/shop.db --rules examples/dcheck.toml` prints the report in Appendix B and exits with code 1. The example database and rules file come from Section 17.

---

## 3. Glossary

| Term | Meaning |
|---|---|
| Rules file | A TOML file with `schema_version = 1` and a list of checks. Default name: `dcheck.toml`. |
| Check | One entry in `[[checks]]`. It has a unique `name`, a `type`, and parameters. |
| Rule type | One of the 8 built-in types: `not_null`, `unique`, `accepted_values`, `in_range`, `foreign_key`, `row_count`, `regex_match`, `custom_sql`. Each type has one Python class. |
| Rule class | A Python class that validates one rule type and runs it. |
| Result | The outcome of one check: `status` is `pass`, `fail`, or `error`. |
| Failures | The number of failing records found by a check. Exact meaning per rule type is in Section 10. |
| Sample | One failing row shown in the report. A sample is an object: column name → value. |
| Severity | `error` (default) or `warning`. A failed `error` check makes the run exit with code 1. A failed `warning` check does not change the exit code. |
| Error status | The check could not run (bad table, bad SQL, timeout). The run continues with the other checks and exits with code 2. |
| Read-only open | SQLite is told to open the database in read-only mode. Writes fail at the SQLite level. |
| Identifier | A table name or column name. Must match `^[A-Za-z_][A-Za-z0-9_]{0,127}$`. |
| `today` | The current UTC date as text, `YYYY-MM-DD`. It is computed once at the start of a run. |
| `N` (in messages) | A non-negative integer, formatted with a plural helper: `1 row`, `2 rows`. |
| Effective sample limit | `--samples` if given, else `settings.sample_limit`. |
| Effective timeout | `check.timeout_seconds` if set, else `--timeout` if given, else `settings.timeout_seconds`. |

---

## 4. Quick facts

| Item | Value |
|---|---|
| Package name | `dcheck` |
| Version | `0.1.0` |
| Python | `>=3.11` |
| Runtime dependency | `click>=8.1,<9` (only this one) |
| Dev dependency | `pytest>=8,<9` |
| Console command | `dcheck` (also `python -m dcheck`) |
| Rules file format | TOML, parsed with stdlib `tomllib` |
| Database library | stdlib `sqlite3` |
| Rule types | 8 (Section 10) |
| Exit codes | 0 = clean, 1 = error-severity check failed, 2 = error status or usage/config problem, 130 = interrupted |
| Output formats | `text` (default) and `json` |
| Encoding | UTF-8 input; text output is pure ASCII; JSON output is pure ASCII |

---

## 5. Tech stack and constraints

- C-1: Python 3.11 or newer. Use only the standard library plus `click`.
- C-2: Do NOT use `rich`, `tabulate`, `pydantic`, `typer`, `colorama`, or any other library. Produce colors with `click.style` and `click.echo`.
- C-3: Parse the rules file with `tomllib.load` (binary mode, UTF-8). Never use `yaml`, `eval`, `exec`, `pickle`, or `importlib` on user input.
- C-4: Use `sqlite3` from the standard library.
- C-5: No `subprocess`, `os.system`, `socket`, `http`, `urllib`, or `requests` imports anywhere under `src/`.
- C-6: Use `pathlib.Path` for file paths. Accept relative and absolute paths. Paths with spaces must work.
- C-7: Source layout is `src/dcheck/`. Build backend is `setuptools` (see Appendix D).
- C-8: All code must pass `python -m compileall src` and the test suite with no warnings that come from our code.

---

## 6. Repository layout

```
<repo root>/
├── DCHECK_SPEC.md            this document (do not edit)
├── README.md                 user guide (Section 21)
├── pyproject.toml            Appendix D
├── .gitignore                .venv/, __pycache__/, .pytest_cache/, *.egg-info/, dist/, build/, examples/shop.db
├── src/
│   └── dcheck/
│       ├── __init__.py       only: __version__ = "0.1.0"
│       ├── __main__.py       calls cli.main()
│       ├── cli.py            click commands: run, validate, rules, init
│       ├── config.py         loads and validates the rules file
│       ├── database.py       read-only SQLite access, identifiers, timeouts
│       ├── engine.py         runs checks, builds RunReport
│       ├── errors.py         exception classes
│       ├── models.py         dataclasses: Settings, CheckDef, RulesConfig, RunContext, RuleOutcome, CheckResult, RunReport
│       ├── report.py         render_text(), render_json(), value formatting, sanitizing
│       └── rules/
│           ├── __init__.py   registry RULES, get_rule(), imports every rule module
│           ├── base.py       Rule ABC, register decorator, RULES dict
│           ├── not_null.py
│           ├── unique.py
│           ├── accepted_values.py
│           ├── in_range.py
│           ├── foreign_key.py
│           ├── row_count.py
│           ├── regex_match.py
│           └── custom_sql.py
├── examples/
│   ├── seed.py               builds examples/shop.db (Section 17.1)
│   ├── dcheck.toml           Appendix A
│   └── shop.db               generated; git-ignored; never committed
└── tests/
    ├── conftest.py           temp-db helpers
    ├── test_config.py
    ├── test_rules.py
    ├── test_security.py
    ├── test_engine.py
    ├── test_report.py
    └── test_cli.py
```

Do not create other source files. Test files may be split further if each Section 18 group stays in its own file.

---

## 7. Architecture

### 7.1 Layer diagram

```
        dcheck CLI  (cli.py)
        run | validate | rules | init | --version
                 |
                 | 1. load + validate rules file
                 v
        config.py  <---- dcheck.toml (TOML; trusted input)
                 |          uses rules/ registry for schema per type
                 | RulesConfig(settings, checks)
                 v
        engine.py ───────────────► report.py ──► text or JSON ──► stdout or --output FILE
           │  runs checks in file order        (formatting, sanitizing)
           │  preflight: table/column exist
           │  per-check timeout, timing, error mapping
           v
        rules/*  (8 classes; each builds SQL or streams rows)
           │  Database helpers only: scalar / rows / stream
           v
        database.py ──► SQLite file opened read-only (mode=ro, URI)
           │            authorizer: SELECT / READ / FUNCTION / RECURSIVE only
           │            progress handler: enforces the per-check deadline
           v
        shop.db  (untrusted data; never written)
```

### 7.2 Data flow for `dcheck run`

1. `cli.py` parses options with click. Bad options → click usage error, exit 2.
2. `config.load_rules_file(path)` reads the TOML file and validates the full schema. Any problem → error messages to stderr, exit 2. The database is not opened yet.
3. `Database(path)` opens the database read-only, sets `timeout=5.0` seconds (SQLite busy timeout), sets `isolation_level=None`, installs the authorizer, and checks that the file is a SQLite database. Any problem → message to stderr, exit 2.
4. `engine.run_checks(config, db, samples=..., timeout=..., ...)` runs every check in file order and returns a `RunReport`.
5. `report.render_text(report)` or `report.render_json(report)` produces the output string.
6. The report goes to stdout, or to the `--output` file. Exit code comes from `report.exit_code` (Section 11.5).

### 7.3 Modules and responsibilities

| Module | Owns | Must not do |
|---|---|---|
| `cli.py` | Option parsing, command dispatch, printing to stdout/stderr, exit codes | Build SQL, touch sqlite3 directly, read TOML |
| `config.py` | TOML reading, schema validation, defaults, error text, CheckDef creation | Open the database |
| `engine.py` | Check order, preflight, timeouts, timing, exception mapping, statuses, summary, exit code | Format output |
| `database.py` | Connection, read-only, authorizer, progress handler/deadline, introspection, identifier rules, query helpers | Know about rule types |
| `rules/*.py` | Validate rule-specific fields; run one rule type; return `RuleOutcome` | Print, open connections, read settings files |
| `report.py` | Sample sanitizing/truncation, text and JSON rendering | Run checks |
| `models.py` | Dataclasses only | Import `database`, `engine`, `report`, or `cli` |
| `errors.py` | Exception classes only | Anything else |

### 7.4 Models (`models.py`, exact fields)

```python
@dataclass(frozen=True)
class Settings:
    timeout_seconds: int = 30
    sample_limit: int = 3
    max_value_length: int = 60

@dataclass(frozen=True)
class CheckDef:
    index: int                       # 1-based position in the file
    name: str
    type: str
    severity: str                    # "error" | "warning"
    description: str                 # "" when absent
    timeout_seconds: int | None      # None when absent
    table: str | None                # None only for custom_sql
    params: dict[str, Any]           # rule-specific, normalized by Rule.validate()

@dataclass(frozen=True)
class RunContext:
    today: str                       # UTC date "YYYY-MM-DD", fixed for the whole run
    sample_limit: int                # effective sample limit for this run

@dataclass
class RuleOutcome:
    passed: bool
    failures: int | None             # None only for row_count
    message: str
    samples: list[dict[str, Any]]    # raw values; engine sanitizes

@dataclass
class CheckResult:
    name: str
    type: str
    severity: str
    description: str
    table: str | None
    status: str                      # "pass" | "fail" | "error"
    failures: int | None
    message: str
    samples: list[dict[str, Any]]    # sanitized + truncated (Section 12.4)
    error_kind: str | None           # None unless status == "error"
    duration_ms: int

@dataclass
class RunReport:
    database: str                    # path exactly as given on the command line
    rules_file: str                  # path exactly as given on the command line
    started_at: str                  # UTC "YYYY-MM-DDTHH:MM:SSZ"
    duration_ms: int
    results: list[CheckResult]       # same order as the checks file
    # properties:
    #   summary -> {"total","passed","failed","warnings","errors"}  (Section 11.6)
    #   exit_code -> int                                            (Section 11.5)
```

```python
@dataclass
class RulesConfig:
    settings: Settings
    checks: list[CheckDef]
```

`RuleOutcome(passed, failures, message, samples)` is used positionally.

`models.py` imports nothing from the package.

### 7.5 Errors (`errors.py`)

```python
class DcheckError(Exception): ...          # base
class RulesFileError(DcheckError): ...     # rules file missing, unreadable, or invalid TOML; message is one line
class ConfigError(DcheckError):            # validation problems
    def __init__(self, messages: list[str]): self.messages = messages
class DatabaseOpenError(DcheckError): ...  # database missing, not a file, cannot open, not a SQLite file
class QueryTimeout(DcheckError): ...       # a query or scan passed its deadline
```

### 7.6 Rule API and registry (`rules/base.py`)

```python
RULES: dict[str, type["Rule"]] = {}

class Rule(ABC):
    type: ClassVar[str]                 # unique rule type name
    summary: ClassVar[str]              # one-line description used by `dcheck rules`
    fields: ClassVar[frozenset[str]]    # extra TOML keys allowed besides common keys

    @classmethod
    @abstractmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate rule-specific keys. Return normalized params, or raise ConfigError."""

    @classmethod
    def targets(cls, check: CheckDef) -> list[tuple[str, str | None]]:
        """(table, column-or-None) pairs that must exist. Default: [(check.table, None)] or []."""

    @abstractmethod
    def run(self, db: "Database", check: CheckDef, ctx: RunContext) -> RuleOutcome: ...

def register(cls: type[Rule]) -> type[Rule]:
    """Add cls to RULES under cls.type. Raise ValueError on duplicate or empty type."""
```

Rules are stateless. The engine creates one instance per check: `get_rule(check.type)()`.

`rules/__init__.py`:
```python
from .base import Rule, RULES, register, get_rule   # get_rule(type) raises KeyError if unknown
from . import (  # noqa: F401  (imports register the classes)
    accepted_values, custom_sql, foreign_key, in_range,
    not_null, regex_match, row_count, unique,
)
```

Common TOML keys handled by `config.py` for every check: `name`, `type`, `severity`, `description`, `timeout_seconds`, and (except `custom_sql`) `table`. A check's allowed keys = common keys + `table` (except `custom_sql`) + `Rule.fields`. Any other key is an unknown-key error.

### 7.7 Adding a new rule (the 4-step contract)

1. Create `src/dcheck/rules/<type>.py`.
2. Subclass `Rule`, set `type` and `fields`, implement `validate`, `run`, and (optionally) `targets`.
3. Decorate the class with `@register`.
4. Import the module in `rules/__init__.py`.

No other file changes are needed. Appendix D is a complete worked example (a `lowercase` rule). This contract is a required feature: the test suite includes the Appendix D rule as a test (without shipping it).

---

## 8. Database layer (`database.py`)

### 8.1 Identifiers

- ID-1: Identifier regex is `^[A-Za-z_][A-Za-z0-9_]{0,127}$`. ASCII letters, digits, and underscore only. First character is a letter or underscore. Length 1 to 128. No dots (no schema prefixes), no quotes, no spaces.
- ID-2: `is_identifier(name) -> bool` tests the regex against a `str` (return `False` for non-strings).
- ID-3: `q(name) -> str` checks `is_identifier(name)`; if it fails it raises `ValueError`. Otherwise it returns `"` + name + `"` (double-quoted identifier).
- ID-4: Identifiers come only from the validated rules file. They are the ONLY text ever joined into SQL. All values (numbers, strings, booleans, dates) are always bound with `?` parameters.
- ID-5: Table and column names resolve case-insensitively, as SQLite does. Never rewrite the user's name to the stored casing; pass the validated name inside double quotes.

### 8.2 Connection setup (`Database.__init__(self, path: str)`)

Steps, in this exact order:

1. `p = Path(path)`. If `not p.exists()` → `DatabaseOpenError(f"database file not found: {path}")`. If `not p.is_file()` → `DatabaseOpenError(f"database path is not a file: {path}")`.
2. Decide the URI. Read the first 20 bytes of the file. If the file has at least 20 bytes and bytes 18 and 19 are both `0x02`, it is a WAL-mode database (SQLite file format header, bytes 18–19). Build `uri = p.resolve().as_uri() + "?mode=ro"`. If it is WAL mode AND the file `<db path>-wal` does not exist, append `"&immutable=1"` to the URI. Use `sqlite3.connect(uri, uri=True, timeout=5.0, isolation_level=None)`. On `sqlite3.Error` → `DatabaseOpenError(f"cannot open database: {e}")`.
   - Why: a WAL-mode database opened with `mode=ro` alone makes SQLite create empty `-shm` and `-wal` files next to it. With `immutable=1` and no `-wal` file present, SQLite reads the file directly and creates nothing. When a `-wal` file already exists, `mode=ro` reads it (it holds committed data); SQLite may then use or create the `-wal`/`-shm` sidecar files, but the database file itself is never written. A non-WAL file is not affected by this step.
3. Install the authorizer (Section 8.3) with `conn.set_authorizer(...)`.
4. Verify the file is a SQLite database: run `SELECT count(*) FROM sqlite_master`. On `sqlite3.DatabaseError` reported as "file is not a database" (or any sqlite3.Error) → close and raise `DatabaseOpenError(f"cannot open database: {e}")`.

Rules:
- DB-1: The database file itself is never modified. `mode=ro` guarantees this. The only files that can appear next to a database are SQLite's own `-wal`/`-shm` sidecar files, and only when a `-wal` file already exists (WAL mode; see step 2). For a WAL-mode database without a `-wal` file, the open uses `immutable=1` and creates no sidecar files.
- DB-2: `isolation_level=None` (autocommit). The tool never runs `BEGIN`, `COMMIT`, or `ROLLBACK`.
- DB-3: `timeout=5.0` gives SQLite a 5-second busy timeout. If the database stays locked, the error surfaces as a `db_error` status.
- DB-4: Do not use `detect_types`, `PRAGMA`s for setup, or any extension loading.
- DB-5: `Database.close()` closes the connection. `run` must close it in a `finally` block.
- DB-9: `Database.conn` is the underlying `sqlite3.Connection` object. Only `database.py` and the tests may use it. Rules and the engine must use the helper methods.

### 8.3 Authorizer (deny by default)

Callback signature: `(action, arg1, arg2, dbname, source) -> int`. It returns `sqlite3.SQLITE_OK` or `sqlite3.SQLITE_DENY`.

Allow ONLY these actions:

| Action | Condition |
|---|---|
| `sqlite3.SQLITE_SELECT` | always |
| `sqlite3.SQLITE_READ` | always |
| `sqlite3.SQLITE_RECURSIVE` | always |
| `sqlite3.SQLITE_FUNCTION` | allow unless the function name (`arg2`, lowercased) is in the deny list |
| `sqlite3.SQLITE_PRAGMA` | allow only when `arg1` (lowercased) is `"table_info"` or `"table_xinfo"`; otherwise deny |

Function deny list: `load_extension`, `readfile`, `writefile`, `edit`, `fts3_tokenizer`.

Deny everything else: INSERT, UPDATE, DELETE, CREATE_*, DROP_*, ALTER_TABLE, ATTACH, DETACH, REINDEX, ANALYZE, TRANSACTION, SAVEPOINT, PRAGMA (other names), and all unknown action codes.

- DB-6: The authorizer callback must never raise an exception. Any unexpected input → return `SQLITE_DENY`.
- DB-7: A denied statement raises `sqlite3.DatabaseError` (subclass `sqlite3.Error`).
- DB-8: Python 3.11+ provides `sqlite3.SQLITE_SELECT`, `SQLITE_READ`, `SQLITE_FUNCTION`, `SQLITE_RECURSIVE`, `SQLITE_PRAGMA`, `SQLITE_OK`, `SQLITE_DENY`. Use those constants. If `SQLITE_RECURSIVE` is missing in a local build, the connection setup raises `DatabaseOpenError("SQLite library is too old")`.
- DB-10: SQLite calls the authorizer for `REINDEX` only when a table or index can be reindexed. A plain `REINDEX` on a database with no indexes does nothing and never reaches the callback; the read-only open and the empty schema make it a harmless no-op. Denial tests must use `REINDEX <index_name>` on a fixture that has an index.

### 8.4 Introspection

- `list_tables() -> list[str]`: returns names of objects in `main` where `type IN ('table', 'view')` and the name does not start with `sqlite_`. Query: `SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name`, then drop names where `name.startswith("sqlite_")` in Python. Do not filter with `LIKE 'sqlite_%'`: `_` is a wildcard in LIKE and would also hide a user table such as `sqliteXusers`.
- `table_columns(table: str) -> list[str] | None`: `SELECT name FROM pragma_table_info(?)` with the table name bound as a parameter. Returns `None` when the result is empty.
- `has_table(name) -> bool`: case-insensitive match against `list_tables()` (compare `.lower()`).
- `has_column(table, column) -> bool`: case-insensitive match against `table_columns(table)` or `False` when the table is missing.
- Both queries must work with the authorizer installed (the `SQLITE_PRAGMA` rule above exists for this). `SQLITE_READ` on `sqlite_master` is allowed.
- The engine caches `list_tables()` and `table_columns()` results for one run in plain dicts.

### 8.5 Deadlines and timeouts

- `time_limit(seconds: float)` is a context manager. On enter: store `deadline = time.monotonic() + seconds`; install `conn.set_progress_handler(handler, 1000)` where `handler()` returns `1` when `time.monotonic() >= deadline`, else `0`. On exit: `conn.set_progress_handler(None, 0)` and clear the deadline.
- `time_exceeded() -> bool`: returns `True` when a deadline is active and `time.monotonic() >= deadline`. Returns `False` when no deadline is active.
- `scalar(sql, params=()) -> Any`: runs `conn.execute(sql, params)`, returns the first column of the first row, or `None` when there is no row.
- `rows(sql, params=()) -> list[dict[str, Any]]`: runs the query. Converts each row to a dict using `cursor.description` names. For duplicate names, helper `dedupe_names(names)` keeps the first occurrence unchanged and renames each later duplicate by appending `_2`, then `_3`, ... until the name is not yet used in the result (input `a, a, a_2` becomes `a, a_2, a_2_2`). Keys are never dropped.
- `stream(sql, params=()) -> Iterator[tuple]`: returns the cursor for row-by-row iteration (used by `regex_match`). The caller iterates; the progress handler covers SQLite work and the rule checks `db.time_exceeded()` per row.
- Timeout mapping: if a `sqlite3.OperationalError` with message `interrupted` occurs AND `time_exceeded()` is `True`, the helper raises `QueryTimeout`. Any other `sqlite3.Error` is re-raised unchanged.
- The numeric limit `seconds` is always an `int` in normal runs (1..600). Internals accept `float` so tests can use tiny values.
- `stream()` iteration can also raise `sqlite3.OperationalError: interrupted`; apply the same mapping.

### 8.6 Query helpers do not know rules

The database layer never builds rule SQL. Rules call `q()` and the helpers. Only `database.py` contains `sqlite3` calls.

---

## 9. Rules file format (`config.py`)

### 9.1 File shape

TOML. Encoding UTF-8. Top-level keys:

| Key | Type | Required | Rule |
|---|---|---|---|
| `schema_version` | integer | yes | must equal `1` |
| `settings` | table | no | keys below |
| `checks` | array of tables | yes | 1 or more entries |

`schema_version` must appear before `[settings]` and `[[checks]]` (TOML syntax rule; mention this in the `init` template comments).

`[settings]` keys (all optional):

| Key | Type | Default | Range |
|---|---|---|---|
| `timeout_seconds` | integer | 30 | 1..600 |
| `sample_limit` | integer | 3 | 0..20 |
| `max_value_length` | integer | 60 | 10..200 |

`[[checks]]` common keys:

| Key | Type | Required | Rule |
|---|---|---|---|
| `name` | string | yes | `^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$`, unique in the file |
| `type` | string | yes | one of the 8 built-in types |
| `severity` | string | no | `error` (default) or `warning` |
| `description` | string | no | 0..500 characters; default `""` |
| `timeout_seconds` | integer | no | 1..600 |
| `table` | string | yes for every type except `custom_sql` | valid identifier (Section 8.1) |

Rule-specific keys are in Section 10. A key that is not allowed for the check's type is an unknown-key error.

TOML integers are 64-bit signed. Bools are NOT integers: where an integer is required, `true`/`false` must fail validation. Check with `type(x) is int` or `isinstance(x, int) and not isinstance(x, bool)`. Numbers where "int or float" is allowed accept both, but never bool. All numbers in rules must be finite: `nan`, `inf`, and `-inf` are rejected by rule validation (`'<key>' must be a finite number`).

### 9.2 Validation order and error messages

`load_rules_file(path: str) -> RulesConfig` (`RulesConfig` is defined in `models.py`, Section 7.4):

1. File missing or not a file → `RulesFileError(f"rules file not found: {path}")`.
2. TOML syntax error (`tomllib.TOMLDecodeError`) → `RulesFileError(f"{path}: {message}")` (the tomllib message includes line and column).
3. Schema validation. Collect ALL problems; do not stop at the first one. Raise `ConfigError(messages)` at the end.

Problem message formats (exact):
- Top level: `top level: <problem>`, e.g. `top level: missing required key 'schema_version'`, `top level: unsupported schema_version 2 (expected 1)`, `top level: unknown key 'check' (did you mean 'checks'?)`.
- Settings: `settings.<key>: <problem>`, e.g. `settings.timeout_seconds: must be an integer between 1 and 600 (got 0)`.
- A check whose `name` is a string that matches the name pattern: `check #<index> ("<name>"): <problem>`.
- A check whose `name` is missing, not a string, or does not match the name pattern: `check #<index>: <problem>`. The bad `name` itself is reported with the name-pattern message, never inside the prefix.

Common problems (use these phrasings):
- Missing key: `missing required key '<key>'`.
- Unknown key: `unknown key '<key>'`; append ` (did you mean '<alt>'?)` when `difflib.get_close_matches(key, allowed, n=1, cutoff=0.6)` finds one.
- Unknown type: `unknown rule type '<type>'`; append a did-you-mean suggestion from the rule type names when one is close.
- Wrong type: `'<key>' must be a string`, `'<key>' must be an integer`, `'<key>' must be an array`, `'<key>' must be a table`.
- Invalid identifier: `'<key>' must be a valid identifier (letters, digits, underscore; must not start with a digit)`.
- Out of range: `'<key>' must be between <min> and <max> (got <value>)`.
- Empty list: `'<key>' must contain at least one item`.
- Too many items: `'<key>' must contain at most <max> items`.
- Name pattern: `'name' must match ^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$`.
- Severity: `'severity' must be 'error' or 'warning'`.
- Description too long: `'description' must be at most 500 characters`.

Validation completes the whole file even when some checks are invalid. Order of messages: top-level and settings first, then checks in file order, and within one check in this key order: name, type, severity, description, timeout_seconds, table, then rule-specific keys.

`[[checks]]` with zero entries → top-level error `checks: must contain at least one check`. `checks` that is not an array of tables → `top level: 'checks' must be an array of tables`. Duplicate name → `check #<index> ("<name>"): duplicate check name` (on the later check).

### 9.3 How config builds CheckDef

1. Read `name` (validate string + pattern). Index = 1-based position in `[[checks]]`.
2. Read `type`. If it is not a string or not in `RULES` → record error; skip the other rule-specific checks for this entry (still validate other entries).
3. Read `severity` (default `error`), `description` (default `""`), `timeout_seconds` (default `None`).
4. For `custom_sql`: `table = None`. For all other types: require and validate `table` with `is_identifier`.
5. Compute allowed keys = `COMMON_KEYS | ({"table"} if type != "custom_sql" else set()) | rule_cls.fields`. Report every key in the TOML table that is not allowed (one message per key, in file order).
6. Call `rule_cls.validate(raw)` where `raw` is the full TOML table for this check (common keys included; the rule ignores them). It must check required rule-specific keys and value rules, and return a normalized `params` dict. On `ConfigError`, prefix each message with the check location and collect.
7. Missing common keys do not stop step 6, but if `type` is valid and the rule's own keys are valid, the rule's validate still runs. If any required common key (`name`, `type`, `table`) is missing, the check cannot become a `CheckDef`; skip it. Any invalidity anywhere means `ConfigError` is raised, so no partial `RulesConfig` is ever returned.

### 9.4 stdout/stderr format for rules problems

`cli.py` prints to stderr:

```
ERROR: invalid rules file: <path>
  - <message 1>
  - <message 2>
```

And for `RulesFileError`: `ERROR: <message>` (single line). Exit code 2 in both cases.

---

## 10. Rule reference

### 10.0 Notation and shared rules

- `{T}` = `q(table)`. `{C}` = `q(column)`. `{C1}`, `{C2}` = quoted key columns. All quoted identifiers already passed the whitelist.
- `?` marks a bound parameter. `{F}` in messages = `failures`. `{t}` / `{c}` in messages = the unquoted table/column names from the rules file.
- Plural helper `p(n, word)`: `f"{n} {word}"` for n == 1, `f"{n} {word}s"` otherwise.
- Every rule validates its own fields in `Rule.validate(raw)` and returns normalized params. All identifier fields must pass `is_identifier`; error message: `'<key>' must be a valid identifier (letters, digits, underscore; must not start with a digit)`.
- `allow_null` (in `accepted_values`, `in_range`, `regex_match`): optional bool, default `true`. When `true`, NULL values are ignored. When `false`, NULL rows count as failures. Must be a TOML bool (error: `'allow_null' must be true or false`).
- `unique` always ignores NULL keys; `not_null` exists to catch NULLs.
- Every rule returns samples as raw `dict`s with the column names from the query. The engine sanitizes them (Section 12.4). Samples are collected only when failures > 0 and the effective sample limit > 0.
- `LIMIT ?` is always bound with `ctx.sample_limit`.
- `ORDER BY` in sample queries makes output deterministic. Ordering NULLs is not a concern because samples never contain NULL keys (except `regex_match` with `allow_null = false`, which emits the NULL sample in scan order first).
- Rows scanned but not returned are never read into memory by SQLite rules; `regex_match` streams with the cursor.

### 10.1 `not_null`

- Purpose: no NULL values in the column.
- Keys: `table`, `column` (required). `fields = frozenset()`.
- Validate: `column` required string + identifier.
- `targets`: `[(table, column)]`.
- SQL count: `SELECT COUNT(*) FROM {T} WHERE {C} IS NULL`
- SQL samples: `SELECT {C} FROM {T} WHERE {C} IS NULL ORDER BY {C} LIMIT ?`
- `failures` = count. `passed` = failures == 0.
- Samples keys: `[column]`.
- Messages: pass `no NULL values in {t}.{c}`; fail `{p(F, "row")} with NULL in {t}.{c}`.

### 10.2 `unique`

- Purpose: no repeated key values.
- Keys: `table` (required); exactly one of `column` (string identifier) or `columns` (array of 2..10 unique identifier strings). `fields = frozenset({"column", "columns"})`.
- Validate: if both or neither of `column`/`columns` are present: `exactly one of 'column' or 'columns' is required`. `columns` errors: not an array → `'columns' must be an array`; fewer than 2 → `'columns' must contain at least 2 items`; more than 10 → `'columns' must contain at most 10 items`; duplicate item → `'columns' must not contain duplicates`; bad item → identifier message with key `columns`.
- Normalized params: `{"columns": [c1, ...]}` (single `column` becomes a one-item list).
- `targets`: `[(table, c) for c in columns]`.
- `key_list` = `columns` joined by `, `; `nonnull` = ` AND `.join(f"{q(c)} IS NOT NULL" for c in columns); `group` = same as `key_list`.
- SQL count (two numbers in one query):
  `SELECT COUNT(*) AS duplicate_groups, COALESCE(SUM(cnt), 0) AS failing_rows FROM (SELECT COUNT(*) AS cnt FROM {T} WHERE {nonnull} GROUP BY {group} HAVING COUNT(*) > 1)`
- `failures` = `failing_rows` (rows whose key appears more than once). `groups` = `duplicate_groups`. `passed` = groups == 0.
- SQL samples: `SELECT {key_list}, COUNT(*) AS occurrences FROM {T} WHERE {nonnull} GROUP BY {group} HAVING COUNT(*) > 1 ORDER BY occurrences DESC, {key_list} LIMIT ?`
- Samples keys: the key columns in order, plus `occurrences`. If a key column is named `occurrences`, `dedupe_names` renames the later duplicate to `occurrences_2` (do not raise).
- Messages: pass `no duplicates in {t}.{cols}` where `{cols}` = column names joined by `, `; fail `{p(F, "row")} share {p(groups, "duplicate value")} in {t}.{cols}`.
- Note: rows where ANY key column is NULL are skipped.

### 10.3 `accepted_values`

- Purpose: every value is in a fixed list.
- Keys: `table`, `column` (required identifier), `values` (required array, 1..500 items), `allow_null` (optional, default `true`). `fields = frozenset({"column", "values", "allow_null"})`.
- Validate: `values` must be an array (`'values' must be an array`); empty → `'values' must contain at least one item`; more than 500 → `'values' must contain at most 500 items`; each item must be int, float, string, or bool (error `'values' must contain only strings, numbers, or booleans`); float items must be finite (`nan`/`inf` → `'values' must contain only finite numbers`). TOML has no null literal, so a null item can never come from a rules file.
- `targets`: `[(table, column)]`.
- `placeholders` = `, `.join(`"?"` for each value). Params = `values` (bound in order; bools bind as 0/1).
- Condition: `allow_null=true` → `{C} IS NOT NULL AND {C} NOT IN ({placeholders})`; `allow_null=false` → `({C} IS NULL OR {C} NOT IN ({placeholders}))`.
- SQL count: `SELECT COUNT(*) FROM {T} WHERE {cond}`, params = `values`. SQL samples: `SELECT {C} FROM {T} WHERE {cond} ORDER BY {C} LIMIT ?`, params = `values + [ctx.sample_limit]` (the condition holds the same `NOT IN` placeholders, so the values are bound again).
- `failures` = count. `passed` = failures == 0.
- Samples keys: `[column]`.
- Messages: pass `all values in {t}.{c} are accepted`; fail `{p(F, "row")} not in the accepted list`.
- Note: comparison follows SQLite rules (column affinity, type order). Document this in README.

### 10.4 `in_range`

- Purpose: numbers or ISO dates fall inside bounds. This also expresses "no dates in the future" (`max = "today"`).
- Keys: `table`, `column` (required identifier), `min`, `max` (each optional; at least one required), `allow_null` (optional, default `true`). `fields = frozenset({"column", "min", "max", "allow_null"})`.
- Validate:
  - Neither `min` nor `max` → `'min' or 'max' is required`.
  - Each bound must be int/float (not bool; finite: `nan`/`inf` → `'<key>' must be a finite number`) OR a string that is `"today"` OR matches `^\d{4}-\d{2}-\d{2}$` and is a real calendar date (`datetime.date.fromisoformat` succeeds). Bad string → `'<key>' must be a number, an ISO date (YYYY-MM-DD), or 'today'`.
  - Numeric and text bounds in the same check → `min and max must both be numbers or both be dates` (a date and `today` are both "text").
  - Both are numbers with `min > max` → `'min' must not be greater than 'max'`.
- `targets`: `[(table, column)]`.
- Resolution: a bound `"today"` becomes `ctx.today`. Numeric bounds stay numbers. ISO date strings stay strings.
- Outside condition: join the parts with ` OR ` in this order: `{C} < ?` (if min), `{C} > ?` (if max). Params in the same order.
  - `allow_null=true`: `{C} IS NOT NULL AND ({outside})`
  - `allow_null=false`: `({C} IS NULL OR {outside})`
- SQL count: `SELECT COUNT(*) FROM {T} WHERE {cond}`, params = the resolved bounds in the order used above. SQL samples: `SELECT {C} FROM {T} WHERE {cond} ORDER BY {C} LIMIT ?`, params = resolved bounds + `[ctx.sample_limit]`.
- `failures` = count. `passed` = failures == 0.
- Samples keys: `[column]`.
- Bound text in the fail message: parts joined by `, `: `min <resolved>` and/or `max <resolved>` (resolved = the value used in SQL: `today` shows the resolved date). Example: `min 0`, `max 2026-12-27`, `min 0, max 100`.
- Messages: pass `all values in {t}.{c} are in range`; fail `{p(F, "row")} outside the allowed range ({bounds})`.
- Note: values compare with SQLite ordering. Dates must be stored as ISO text `YYYY-MM-DD`. For timestamp columns, use `custom_sql` with SQLite `datetime('now')`. Document both notes in README.

### 10.5 `foreign_key`

- Purpose: every value exists in another table's column (referential integrity).
- Keys: `table`, `column`, `ref_table`, `ref_column` (all required identifiers). `fields = frozenset({"column", "ref_table", "ref_column"})`.
- Validate: each required key is a string and a valid identifier.
- `targets`: `[(table, column), (ref_table, ref_column)]`.
- NULLs in the child column are always ignored.
- SQL count: `SELECT COUNT(*) FROM {T} AS child WHERE child.{C} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {RT} AS parent WHERE parent.{RC} = child.{C})`
- `failures` = count of child rows with a non-NULL value missing from the referenced column. `passed` = failures == 0.
- SQL samples: `SELECT DISTINCT child.{C} FROM {T} AS child WHERE child.{C} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM {RT} AS parent WHERE parent.{RC} = child.{C}) ORDER BY 1 LIMIT ?`
- Samples keys: `[column]` (missing values, distinct).
- Messages: pass `all values in {t}.{c} exist in {rt}.{rc}`; fail: `1 row has {t}.{c} values missing from {rt}.{rc}` when F == 1, else `{F} rows have {t}.{c} values missing from {rt}.{rc}`.
- The referenced column does not need a UNIQUE constraint or index. Self-references (`ref_table == table`) work.

### 10.6 `row_count`

- Purpose: table size is within bounds (also used to detect an empty or missing load).
- Keys: `table` (required), `min`, `max` (optional non-negative integers, not bool; at least one required). `fields = frozenset({"min", "max"})`.
- Validate: neither present → `'min' or 'max' is required`; not int → `'<key>' must be an integer`; negative → `'<key>' must not be negative`; both present and `min > max` → `'min' must not be greater than 'max'`.
- `targets`: `[(table, None)]`.
- SQL: `SELECT COUNT(*) FROM {T}` → `n`.
- `passed` = (`min is None or n >= min`) and (`max is None or n <= max`). `failures` is ALWAYS `None` for this rule. Samples: `[]`.
- Expectation text: only min → `at least {min}`; only max → `at most {max}`; both → `between {min} and {max}`.
- Messages: pass `table {t} has {n} rows`; fail `table {t} has {n} rows; expected {expectation}`.

### 10.7 `regex_match`

- Purpose: text values match a Python regular expression. Evaluated in Python by streaming rows (no SQL function registration).
- Keys: `table`, `column` (required identifier), `pattern` (required string), `mode` (optional `"full"` default, or `"search"`), `allow_null` (optional, default `true`). `fields = frozenset({"column", "pattern", "mode", "allow_null"})`.
- Validate: `pattern` must be a string of 1..500 characters that compiles with `re.compile` (on `re.error`, message: `'pattern' is not a valid regular expression: <re error>`); `mode` must be `full` or `search` (`'mode' must be 'full' or 'search'`).
- `targets`: `[(table, column)]`.
- Algorithm:
  1. `rx = re.compile(pattern)`.
  2. `failures = 0`, `samples = []`.
  3. If `allow_null == False`: `nulls = SELECT COUNT(*) FROM {T} WHERE {C} IS NULL`. Add `nulls` to `failures`. If `nulls > 0` and `len(samples) < ctx.sample_limit`: append `{column: None}` to samples.
  4. Open `cursor = db.stream(f"SELECT {C} FROM {T} WHERE {C} IS NOT NULL")`.
  5. For each row (value = row[0]): if `db.time_exceeded()` → raise `QueryTimeout`. Convert `value` to text: `str` stays as-is; `bytes` → `value.decode("utf-8", errors="replace")`; other types → `str(value)`. Test: `rx.fullmatch(text)` for `full`, `rx.search(text)` for `search`. On no match: `failures += 1`; if `len(samples) < ctx.sample_limit`: append `{column: value}` (the ORIGINAL value, before conversion).
  6. `passed` = failures == 0.
- Samples are in table scan order (no ORDER BY). Keys: `[column]`.
- Messages: pass `all values in {t}.{c} match the pattern`; fail: `1 row does not match the pattern` when F == 1, else `{F} rows do not match the pattern`.
- Deadline: the loop checks `db.time_exceeded()` on every row. SQLite progress handler covers step 3 and the initial query.
- Memory is constant: the cursor is iterated, never fetched into a list.

### 10.8 `custom_sql`

- Purpose: escape hatch. The user writes SQL. Any row the SQL returns is a failure.
- Keys: `sql` (required string). `fields = frozenset({"sql"})`. No `table` key allowed.
- Validate: `sql` must be a string with 1..10000 characters after stripping. Normalize: `s = sql.strip()`; if `s.endswith(";")`: remove that one character and strip again; if empty → `'sql' must not be empty`. After normalization, `s` must start with `SELECT` or `WITH`: `re.match(r"(?i)^(select|with)\b", s)` or `re.match(r"^(select|with)\b", s, re.IGNORECASE)` — do NOT write `^(?i)`, Python raises `re.error: global flags not at the start of the expression` for it. No match → `'sql' must start with SELECT or WITH`. Normalized param: `{"sql": s}`. Leading SQL comments before SELECT are NOT accepted by validation.
- `targets`: `[]` (no preflight; SQL errors surface at run time as `invalid_sql`).
- Count SQL: `SELECT COUNT(*) FROM (\n{s}\n) AS _dcheck`. The newlines matter: a trailing `-- line comment` in `s` must not comment out the closing parenthesis.
- Sample SQL (only when count > 0 and sample limit > 0): `SELECT * FROM (\n{s}\n) AS _dcheck LIMIT ?` bound with `ctx.sample_limit`.
- `failures` = row count returned by the query. `passed` = failures == 0. Samples keys: the column names returned by the query (from `cursor.description`, deduplicated per Section 8.5).
- Messages: pass `query returned no rows`; fail `query returned {p(F, "row")}`.
- `sqlite3.Error` raised while running count or samples is mapped by the engine to `error_kind = "invalid_sql"`.
- The query runs up to twice (count, then samples). If the count is 0, samples are not fetched. The user SQL must not include a trailing semicolon (normalized away) and SQLite's own single-statement rule rejects multiple statements.

### 10.9 Built-in summary table

| type | rows checked | ignore NULL | `failures` means | samples |
|---|---|---|---|---|
| `not_null` | all | no | NULL rows | NULL column values |
| `unique` | non-NULL keys | yes | rows in duplicate groups | key columns + `occurrences` |
| `accepted_values` | all (or non-NULL) | default yes | rows not in list (+ NULL rows if `allow_null=false`) | column values |
| `in_range` | all (or non-NULL) | default yes | rows outside bounds (+ NULL rows if `allow_null=false`) | column values |
| `foreign_key` | non-NULL child values | yes | child rows missing a parent | distinct child values |
| `row_count` | table | n/a | always `null` | none |
| `regex_match` | non-NULL (or all) | default yes | rows not matching (+ NULL rows if `allow_null=false`) | column values (raw) |
| `custom_sql` | query result | n/a | rows returned | query rows |

---

## 11. Engine behavior (`engine.py`)

### 11.1 Entry point

```python
def run_checks(
    config: RulesConfig,
    db: Database,
    *,
    database: str,          # display path, exactly as given on the command line
    rules_file: str,        # display path, exactly as given on the command line
    samples: int | None = None,   # CLI --samples override
    timeout: int | None = None,   # CLI --timeout override
    today: str | None = None,     # test hook; default = current UTC date
) -> RunReport
```

- `started_at` = current UTC time formatted `YYYY-MM-DDTHH:MM:SSZ` (no microseconds). Capture with `datetime.now(timezone.utc)`.
- `today` default = `datetime.now(timezone.utc).date().isoformat()`.
- Effective sample limit = `samples` if not `None` else `config.settings.sample_limit`.
- Effective timeout for a check = `check.timeout_seconds` if not `None`, else CLI `timeout` if not `None`, else `config.settings.timeout_seconds`.
- `ctx = RunContext(today=today, sample_limit=effective_sample_limit)`.
- The engine uses a monotonic timer (`time.perf_counter`) for all durations. `duration_ms = int(round(seconds * 1000))`.

### 11.2 Per-check procedure (in file order, one at a time)

1. Start the check timer.
2. Preflight identifiers: `targets = rule_cls.targets(check)`. For each `(table, column)` in order:
   - if not `db.has_table(table)` → error status, `error_kind="missing_table"`, message `table "{table}" not found in database`; stop this check.
   - if column is not `None` and not `db.has_column(table, column)` → error status, `error_kind="missing_column"`, message `column "{column}" not found in table "{table}"`; stop this check.
3. Run the rule inside the deadline:
   ```python
   with db.time_limit(limit):
       outcome = get_rule(check.type)().run(db, check, ctx)
   ```
4. Map exceptions (in this order):
   - `QueryTimeout` → error, `error_kind="timeout"`, message `check timed out after {limit}s`, failures `None`, samples `[]`.
   - `sqlite3.Error` → error; if `check.type == "custom_sql"`: `error_kind="invalid_sql"`, message `invalid SQL: {cleaned str(e)}`; otherwise `error_kind="db_error"`, message `database error: {cleaned str(e)}`; failures `None`, samples `[]`.
   - Any other `Exception` → error, `error_kind="internal_error"`, message `internal error: {ExcTypeName}: {cleaned str(e)}`, failures `None`, samples `[]`. Do NOT re-raise: continue with the next check.
   - `KeyboardInterrupt` is NOT caught here; it propagates to the CLI.
5. Success path: `status = "pass"` if `outcome.passed` else `"fail"`; `failures = outcome.failures`; `message = clean_message(outcome.message)`; `samples = sanitize_samples(outcome.samples, config.settings.max_value_length)` (only when status is `fail`; for `pass` use `[]`); `error_kind = None`.
6. Stop the check timer, set `duration_ms`.

The error status rules always produce `failures = None` and `samples = []`, with `table = check.table` and the check's `severity`, `description` copied to the result.

The rule instance is created per check, after preflight passes.

### 11.3 Why preflight is separate

Preflight gives clean, stable messages (`missing_table`, `missing_column`) for the two most common setup mistakes. `custom_sql` has no preflight; its SQL errors arrive as `invalid_sql`.

### 11.4 Run completion

`RunReport(database, rules_file, started_at, duration_ms, results)` with `results` in file order. `duration_ms` = whole time from step 1 of the first check to the end (including preflight, excluding report rendering and config loading).

### 11.5 Exit code

| Condition | Exit code |
|---|---|
| Any result with `status == "error"` | 2 |
| Else any result with `status == "fail"` and `severity == "error"` | 1 |
| Else (all pass, or only `warning` checks failed) | 0 |

Priority: errors (2) beat failures (1).

### 11.6 Summary counts

| Key | Counts results with |
|---|---|
| `total` | everything (= `len(results)`) |
| `passed` | `status == "pass"` |
| `failed` | `status == "fail"` and `severity == "error"` |
| `warnings` | `status == "fail"` and `severity == "warning"` |
| `errors` | `status == "error"` (any severity) |

`total == passed + failed + warnings + errors` always.

### 11.7 Interrupt behavior

`cli.py` catches `KeyboardInterrupt` around the whole run and validation, prints `Interrupted.` (with a newline) to stderr, closes nothing else, and exits with 130. The database connection is closed in a `finally` block on every path.

---

## 12. Output formats (`report.py`)

### 12.1 Functions

```python
def render_text(report: RunReport, *, color: bool = False, quiet: bool = False) -> str
def render_json(report: RunReport) -> str
def sanitize_samples(samples: list[dict], max_value_length: int) -> list[dict]
def clean_message(text: str) -> str
def clean_text(text: str) -> str
def ascii_safe(text: str) -> str
```

Rendering is pure: it returns a string. `cli.py` prints it with `click.echo(text, nl=False, color=color)` (the string already ends with a newline).

### 12.2 Text format (normative)

- The whole text output is ASCII only. `ascii_safe()` (Section 12.4) is applied to every dynamic text piece before printing: the two header paths, each message, each sample key, and each formatted sample value. Non-ASCII characters appear as `\uXXXX` or `\UXXXXXXXX` escapes; string sample values also go through `json.dumps(..., ensure_ascii=True)`.
- ANSI color is optional and only used when `color=True`. The tokens `PASS`, `FAIL`, `ERROR` are never changed; only wrapped in color codes. Colors: PASS green, FAIL red (red for error severity) or yellow (for warning severity), ERROR red on the status token. Header/summary lines are not colored.
- Layout, line by line:

1. Unless `quiet`: header line `dcheck {version} | database: {report.database} | rules: {report.rules_file}`, then one blank line.
2. Table header row: `Status`, `Check`, `Severity`, `Message`.
3. One row per result (in `quiet` mode only rows whose status is not `pass`). Row cells in order: status token (`PASS`/`FAIL`/`ERROR`), check name, severity, message. Cell widths for the first three columns: `w1 = max(len("Status"), max over shown rows of len(status token))`, `w2 = max(len("Check"), max over shown rows of len(name))`, `w3 = max(len("Severity"), max over shown rows of len(severity))`. Each of those three cells is left-justified and padded with spaces to its width. Cells are separated by two spaces. The message is last and is not padded. Each line is right-stripped. The header row uses the same widths.
4. Under each shown row whose status is `fail` or `error` and whose `samples` list is not empty: a sample header line: 4 spaces + `samples:`. Then for each sample dict: 6 spaces + `key = value` pairs joined by `, `, keys in dict order.
5. If `quiet` and there are no rows to show: do not print the table header row.
6. If any table line was printed (header row or at least one result row), print one blank line. Then the summary line: `Summary: {passed} passed, {failed} failed, {warnings} {warning_word}, {errors} errors in {seconds} s` where `warning_word` is `warning` when warnings == 1 else `warnings`, and `seconds = f"{report.duration_ms / 1000:.2f}"`. The summary line is always printed (also in `quiet` mode) and is the first line of output when nothing else was printed.

- Sample value formatting for text: `str` → `json.dumps(value, ensure_ascii=True)`; `None` → `NULL`; anything else (int, float, bool) → `str(value)`. Values are already sanitized and truncated by the engine.
- There is no trailing blank line after the summary; the output ends with exactly one `\n`.
- A minimal example when every check passes (text mode, not quiet):

```
dcheck 0.1.0 | database: shop.db | rules: dcheck.toml

Status  Check               Severity  Message
PASS    orders_id_not_null  error     no NULL values in orders.id

Summary: 1 passed, 0 failed, 0 warnings, 0 errors in 0.01 s
```

- For a check that errored, the row uses the token `ERROR` and the message from Section 11.2 (for example `check timed out after 1s`); `error` rows never have samples.

### 12.3 JSON format (normative)

`render_json(report)` returns `json.dumps(payload, indent=2, ensure_ascii=True) + "\n"` with exactly these keys:

```json
{
  "schema_version": 1,
  "tool": {"name": "dcheck", "version": "0.1.0"},
  "run": {
    "database": "examples/shop.db",
    "rules_file": "examples/dcheck.toml",
    "started_at": "2026-12-27T09:00:00Z",
    "duration_ms": 41
  },
  "summary": {"total": 3, "passed": 1, "failed": 1, "warnings": 0, "errors": 1},
  "checks": [
    {
      "name": "orders_id_not_null",
      "type": "not_null",
      "severity": "error",
      "description": "",
      "table": "orders",
      "status": "pass",
      "failures": 0,
      "message": "no NULL values in orders.id",
      "samples": [],
      "error_kind": null,
      "duration_ms": 1
    },
    {
      "name": "orders_status_accepted",
      "type": "accepted_values",
      "severity": "error",
      "description": "Status must use the known values.",
      "table": "orders",
      "status": "fail",
      "failures": 1,
      "message": "1 row not in the accepted list",
      "samples": [{"status": "pendig"}],
      "error_kind": null,
      "duration_ms": 2
    },
    {
      "name": "orders_slow_check",
      "type": "custom_sql",
      "severity": "error",
      "description": "",
      "table": null,
      "status": "error",
      "failures": null,
      "message": "check timed out after 1s",
      "samples": [],
      "error_kind": "timeout",
      "duration_ms": 1003
    }
  ]
}
```

- The JSON block above abbreviates whitespace (nested objects on one line) to keep this document short. The normative layout is exactly `json.dumps(payload, indent=2, ensure_ascii=True) + "\n"`, which puts every key on its own line. Tests must parse the JSON, never compare its text.
- Key order is exactly as shown. Types: `schema_version` int; `run.database`/`run.rules_file` strings as given on the command line; `run.started_at` UTC string; all `duration_ms` ints; `failures` int or null; `samples` array (never null); `error_kind` one of `timeout`, `missing_table`, `missing_column`, `invalid_sql`, `db_error`, `internal_error`, or null; `description` always a string (`""` when absent); `table` string or null.
- `tool.version` equals `dcheck.__version__`.
- JSON is never colored and never quiet-filtered.

### 12.4 Sanitizing and truncation (shared by both formats)

`sanitize_samples(samples, max_value_length)` returns new dicts; input dicts are not changed. For each value:

| Input type | Output in `samples` |
|---|---|
| `None` | `None` |
| `bool` | unchanged |
| `int` | unchanged |
| `float`, finite | unchanged |
| `float`, not finite | `"Infinity"`, `"-Infinity"`, or `"NaN"` (strings) |
| `str` | `clean_text(value)`, then truncated |
| `bytes` | `"<blob N bytes>"` where N = `len(value)` |
| anything else | `clean_text(str(value))`, then truncated |

Truncation: if the cleaned string is longer than `max_value_length`, the result is `s[:max_value_length - 3] + "..."` (so the result length is exactly `max_value_length`). Never shorten below 10 characters.

`clean_text(text)` replaces each character whose code point is below 32, or between 127 and 159 inclusive, with the 4-character escape `\xNN` (uppercase hex, e.g. `\x1B`, `\x07`). This stops database values from injecting terminal control codes. All other characters stay unchanged.

`ascii_safe(text)`: first apply `clean_text(text)`, then replace every character with code point above 126: code points up to 0xFFFF become `\uXXXX`, higher ones become `\UXXXXXXXX` (uppercase hex, 4 or 8 digits). The result is pure ASCII. Only the text renderer uses it (Section 12.2); JSON reaches ASCII through `ensure_ascii=True`.

`clean_message(text)`: replace every run of whitespace (`re.sub(r"\s+", " ", text)`), strip, apply `clean_text`, then truncate to 500 characters with the same `"..."` rule. Used for every `message` in every status.

Sample columns are never renamed in `report.py`; the names were fixed by `Database.rows()` (Section 8.5).

---

## 13. CLI reference (`cli.py`)

### 13.1 Command summary

```
dcheck --version
dcheck run --db PATH --rules PATH [--format text|json] [--samples N] [--timeout S] [--output PATH] [--no-color] [--quiet]
dcheck validate --rules PATH
dcheck rules
dcheck init [--path PATH] [--force]
```

- `dcheck` with no subcommand: print the root help to stdout, exit 0. Click's default no-argument behavior exits with code 2, so implement this with `@click.group(invoke_without_command=True)` and, inside the group callback, `if ctx.invoked_subcommand is None: click.echo(ctx.get_help()); ctx.exit(0)`.
- Root help lists the commands with one line each:
  - `run` — Run all checks against a SQLite database and print a report.
  - `validate` — Check a rules file for mistakes without opening a database.
  - `rules` — List the built-in rule types.
  - `init` — Create a starter rules file.
- Root help epilog:
  ```
  Examples:
    dcheck run --db shop.db --rules dcheck.toml
    dcheck run --db shop.db --rules dcheck.toml --format json
    dcheck validate --rules dcheck.toml
  ```
- `--version` (on the root command): prints `dcheck 0.1.0` to stdout, exit 0.
- Every command and every option has a one-line help text shown with `--help`.
- Usage errors (unknown option, missing required option, bad choice, out-of-range number) are click usage errors: message to stderr, exit 2.

### 13.2 `run`

| Option | Type | Default | Help text |
|---|---|---|---|
| `--db PATH` | string, required | — | Path to the SQLite database file. It is opened read-only. |
| `--rules PATH` | string, required | — | Path to the rules file (TOML). |
| `--format FMT` | choice `text`, `json` | `text` | Output format. |
| `--samples N` | int 0..20 | not set | Failing rows to show per check. Overrides settings.sample_limit. |
| `--timeout S` | int 1..600 | not set | Per-check timeout in seconds. Overrides settings.timeout_seconds. |
| `--output PATH` | string | not set | Write the report to this file instead of stdout. |
| `--no-color` | flag | off | Do not use colors. |
| `--quiet` | flag | off | Show only checks that did not pass, plus the summary (text format only). |

Execution order (strict):
1. `config.load_rules_file(rules)` → problems: stderr per Section 9.4, exit 2.
2. `Database(db)` → `DatabaseOpenError`: stderr `ERROR: {message}`, exit 2.
3. `engine.run_checks(config, db, database=db, rules_file=rules, samples=samples, timeout=timeout)`; `db.close()` in `finally`.
4. Render.
5. Deliver and exit with `report.exit_code`.

Color decision (text format to stdout only): `use_color = (not no_color) and ("NO_COLOR" not in os.environ) and sys.stdout.isatty()`. Reports written with `--output`, and all JSON, use `color=False`. When `use_color` is false the output contains no ANSI escape codes.

Delivery:
- No `--output`: `click.echo(rendered, nl=False, color=use_color)` to stdout.
- With `--output`: write `rendered` (always rendered with `color=False`; JSON ignores `--quiet`) to the file as UTF-8 with `newline="\n"`. On `OSError` → stderr `ERROR: cannot write report to {path}: {reason}`, exit 2. On success → stdout line `Report written to {path}`, exit with `report.exit_code`.

`--quiet` changes only the text rendering (Section 12.2). It has no effect on JSON.

### 13.3 `validate`

- Option: `--rules PATH` (required).
- Success: stdout `OK: {n} checks` with plural helper (`OK: 1 check`, `OK: 11 checks`), exit 0.
- Problems: same stderr format as Section 9.4, exit 2.
- Does not open a database and does not check that tables or columns exist.

### 13.4 `rules`

Prints to stdout, exit 0. Types sorted alphabetically. Exact format:

```
Built-in rule types (8):

  accepted_values   Column values must be in a fixed list.
  custom_sql        Your own SELECT query. Each returned row is a failure.
  foreign_key       Every value must exist in another table's column.
  in_range          Numbers or ISO dates must fall inside min/max bounds.
  not_null          Column must not contain NULL.
  regex_match       Text values must match a regular expression.
  row_count         Table must have between min and max rows.
  unique            Column (or column set) must not repeat.
```

The type column is left-justified to 16 characters, then two spaces, then the summary. The list comes from the registry (`sorted(RULES)`), and the summaries from one attribute per rule class (`summary: ClassVar[str]`, added to the `Rule` base class in Section 7.6 as a required class attribute).

### 13.5 `init`

- Options: `--path PATH` (default `dcheck.toml`), `--force` (flag).
- If the file exists and `--force` is not given: stderr `ERROR: {path} already exists (use --force to overwrite)`, exit 2.
- Writes the template: Appendix A content, prefixed by these comment lines:
  ```
  # dcheck rules file. schema_version must stay the first key.
  # Rule reference: run `dcheck rules` or see README.md.
  # Validate without a database: dcheck validate --rules <this file>
  ```
- Success: stdout `Created {path}`, exit 0. Other `OSError`: stderr `ERROR: cannot write {path}: {reason}`, exit 2.

---

## 14. Security requirements

Threat model: the rules file is written by the project and is trusted. The database is untrusted DATA: its values, schema names, and size are hostile until proven otherwise. Reports may land in shared CI logs, so output must be safe there too. The tool runs with the permissions of the local user who calls it.

| ID | Requirement | Implementation | Required test |
|---|---|---|---|
| SEC-1 | The database file is opened read-only and never changed. Missing files are never created. | URI `mode=ro` (plus `immutable=1` for WAL databases without a `-wal` file) with `uri=True` (Section 8.2); existence check before connect. | Hash of the DB file is identical before and after every test run. Missing DB → `DatabaseOpenError`, file still does not exist. `test_sec_1_wal_no_sidecars`: a WAL-mode database (created with `PRAGMA journal_mode=WAL`, closed cleanly) has no sidecar files before or after a run, and checks give correct results. |
| SEC-2 | No SQL statement can change data or schema, even if a rule is malicious. | Layered: `mode=ro`; authorizer deny-by-default (Section 8.3); `custom_sql` wrapped as a subquery; SQLite single-statement rule. | Direct test through `db.conn.execute(...)`: `INSERT`, `UPDATE`, `DELETE`, `DROP TABLE`, `CREATE TABLE`, `ALTER TABLE`, `ATTACH DATABASE`, `DETACH`, `REINDEX <index_name>` (on a fixture database that has at least one index; plain `REINDEX` with no index is a no-op, see DB-10), `VACUUM`, `PRAGMA writable_schema=ON`, `BEGIN`, `load_extension('x')` each raise `sqlite3.Error`. Normal `SELECT` and `WITH RECURSIVE` still work. |
| SEC-3 | Values never become SQL. | All literal values are `?` parameters. Only validated identifiers (regex whitelist, regex has no quote character) can be quoted and joined into SQL via `q()`. | `accepted_values = ["x') OR 1=1 --"]` behaves as a plain string. `table = "orders; DROP TABLE orders"` fails validation. |
| SEC-4 | No code execution from input. | TOML via `tomllib`; no `eval`, `exec`, `pickle`, `importlib`, `yaml`. Plugins cannot be loaded from outside the package. | Import scan test: none of those names appear in `src/` (the word `importlib` only allowed inside this spec, not in code). |
| SEC-5 | No network access. | No networking module imports in `src/`. | Runtime test: monkeypatch `socket.socket.connect` and `socket.create_connection` to raise; a full `run` still succeeds. |
| SEC-6 | Every check has a hard time limit. | SQLite progress handler + `time_exceeded()` in `regex_match` loop (Section 8.5). Timeout → status `error`, `error_kind="timeout"`. | `custom_sql` with infinite recursive CTE (`WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c`) and `timeout_seconds = 1` → error, kind `timeout`, finishes in under 3 seconds. `regex_match` under `db.time_limit(0.000001)` raises `QueryTimeout`. |
| SEC-7 | Resource use is bounded. | `sample_limit` 0..20; `max_value_length` 10..200; `values` 1..500; `pattern` 1..500 chars; `sql` 1..10000 chars; `columns` 2..10; messages capped at 500 chars; `regex_match` streams rows (constant memory). | Validation boundary tests; a table scan test proves no fetchall in `regex_match` (cursor iteration only). |
| SEC-8 | Database values cannot inject terminal control codes. | `clean_text()` escapes code points < 32, 127..159 as `\xNN` in samples and messages (Section 12.4). Text output is pure ASCII. JSON uses ASCII escapes. | Seed a value containing `\x1b[31m` and `\x07`; text and JSON output contain the printable `\x1B[31m` text and no raw escape byte. |
| SEC-9 | The tool writes nothing except the file the user asked for (plus SQLite's own `-wal`/`-shm` sidecar files only when a WAL `-wal` file already exists, per DB-1). | No temp files, no caches, no logs. Only `--output` and `init` write files. `init` refuses to overwrite without `--force`. | Tests check the directory listing before and after a run on a normal and on a WAL database (only the expected output file, if any, appears). |
| SEC-10 | Minimal, trusted dependencies. | Runtime dependency: `click` only. No post-install scripts. No native extensions beyond the stdlib. | `pyproject.toml` inspection test; `pip show` not needed. |
| SEC-11 | File-path safety. | Read paths are used as given. No path is built from database content or rule names. `--output` and `init --path` write only to the exact path the user typed. | Test that a DB in a folder with spaces works; test that `init` does not touch other files. |
| SEC-12 | Errors never leak a traceback to the user. | `cli.py` catches `DcheckError`, `OSError` where specified, `KeyboardInterrupt`. Unexpected rule exceptions become `internal_error` results with `ExceptionType: message` only. | CLI test with a broken rule (monkeypatch) shows a clean `internal error:` message and exit 2, no traceback, other checks still reported. |

`errors.py` and `config.py` never print. Only `cli.py` writes to stdout/stderr.

---

## 15. Usability requirements

| ID | Requirement |
|---|---|
| UX-1 | Every user-facing error says what is wrong and what to do next: missing file → path shown; bad rule → file, check number, check name, key, and a suggestion when close. |
| UX-2 | Config errors are reported together (all of them), never one per run. |
| UX-3 | `dcheck validate` works with no database. Agents and users can check a rules file first. |
| UX-4 | `dcheck init` and `dcheck rules` let a new user start in under a minute. `dcheck run --help` shows every option with a one-line help text. |
| UX-5 | Exit codes are stable and documented in README: 0 clean, 1 error-severity failure, 2 error status or usage/config problem, 130 interrupted. |
| UX-6 | Text output is readable in a terminal and safe in a pipe: ASCII only, columns aligned, colors only on a TTY with no `NO_COLOR` and no `--no-color`. |
| UX-7 | Failing checks show up to N sample rows by default (3); `--samples 0` hides them; `--samples N` changes N. |
| UX-8 | JSON output is deterministic in key order and check order and is valid strict JSON (no NaN/Infinity literals). |
| UX-9 | Paths with spaces and non-ASCII folder names work on all platforms. Relative paths display exactly as typed. |
| UX-10 | Checks run in file order and results print in file order, so output maps to the rules file. |
| UX-11 | A single broken check (error status) never stops the other checks. |
| UX-12 | `--quiet` is usable in CI: only problems and the summary are printed, and the exit code carries the result. |

---

## 16. Error matrix

| Situation | Stream | Message (exact or template) | Exit |
|---|---|---|---|
| Rules file missing | stderr | `ERROR: rules file not found: {path}` | 2 |
| Rules file invalid TOML | stderr | `ERROR: {path}: {tomllib message}` | 2 |
| Rules file semantic errors | stderr | `ERROR: invalid rules file: {path}` then `  - {msg}` lines | 2 |
| Database file missing | stderr | `ERROR: database file not found: {path}` | 2 |
| Database path is not a file | stderr | `ERROR: database path is not a file: {path}` | 2 |
| Database cannot open / not SQLite | stderr | `ERROR: cannot open database: {sqlite message}` | 2 |
| Missing or bad CLI option | stderr | click usage error | 2 |
| Missing table | report | status `error`, `missing_table`, `table "{name}" not found in database` | 2 |
| Missing column | report | status `error`, `missing_column`, `column "{col}" not found in table "{table}"` | 2 |
| Timeout | report | status `error`, `timeout`, `check timed out after {limit}s` | 2 |
| Bad SQL in `custom_sql` | report | status `error`, `invalid_sql`, `invalid SQL: {msg}` | 2 |
| Other SQLite error | report | status `error`, `db_error`, `database error: {msg}` | 2 |
| Unexpected exception in a rule | report | status `error`, `internal_error`, `internal error: {Type}: {msg}` | 2 |
| `--output` cannot be written | stderr | `ERROR: cannot write report to {path}: {reason}` | 2 |
| `init` file exists, no `--force` | stderr | `ERROR: {path} already exists (use --force to overwrite)` | 2 |
| Ctrl+C | stderr | `Interrupted.` | 130 |
| All checks pass, or only warnings failed | report | normal report | 0 |
| Error-severity check failed | report | normal report | 1 |

---

## 17. Example project

The example must give one pass and one fail path for most rule types. It is the acceptance fixture for the whole tool.

### 17.1 `examples/seed.py`

- Run as `python examples/seed.py [--force]` from any working directory.
- DB path = `Path(__file__).resolve().with_name("shop.db")`.
- If the file exists and `--force` is absent: print `examples/shop.db already exists (use --force to rebuild)` to stderr, exit 1.
- With `--force`: delete the existing file first.
- Creates the tables, inserts the rows below in one transaction, commits, closes.
- Prints `Created {absolute path} (5 customers, 9 orders)` to stdout, exit 0.
- `T` = `datetime.now(timezone.utc).date()`. All dates are stored as ISO text `YYYY-MM-DD`.

Schema:
```sql
CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  email TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL,
  status TEXT NOT NULL,
  total REAL NOT NULL,
  order_date TEXT NOT NULL,
  coupon_code TEXT
);
```

`customers` (id, email, created_at):

| id | email | created_at |
|---|---|---|
| 1 | ana@example.com | T - 60 days |
| 2 | ben@example.com | T - 59 days |
| 3 | ana@example.com | T - 58 days |
| 4 | cara@example.com | T - 57 days |
| 5 | dan@example.com | T - 50 days |

`orders` (id, customer_id, status, total, order_date, coupon_code):

| id | customer_id | status | total | order_date | coupon_code |
|---|---|---|---|---|---|
| 1 | 1 | paid | 42.50 | T - 40 days | SAVE10 |
| 2 | 2 | shipped | 18.00 | T - 39 days | NULL |
| 3 | 1 | pending | 5.00 | T - 38 days | WELCOME |
| 4 | 3 | paid | 99.99 | T - 37 days | SAVE10 |
| 5 | 2 | pendig | 20.00 | T - 36 days | NULL |
| 6 | 4 | paid | -10.00 | T - 35 days | NEW20 |
| 7 | 99 | pending | 12.00 | T - 34 days | NULL |
| 8 | 5 | pending | 7.50 | T + 7 days | ab-1 |
| 9 | 3 | shipped | 0.00 | T - 33 days | NULL |

`total` is inserted as a REAL (float). `coupon_code` is NULL where shown as NULL.

### 17.2 `examples/dcheck.toml`

Exact content in Appendix A. 11 checks, in the order below.

### 17.3 Expected results

With `dcheck run --db examples/shop.db --rules examples/dcheck.toml --format json`:

| # | name | type | severity | status | failures | message | samples |
|---|---|---|---|---|---|---|---|
| 1 | customers_id_not_null | not_null | error | pass | 0 | `no NULL values in customers.id` | [] |
| 2 | customers_email_unique | unique | error | fail | 2 | `2 rows share 1 duplicate value in customers.email` | `[{"email": "ana@example.com", "occurrences": 2}]` |
| 3 | customers_created_not_future | in_range | error | pass | 0 | `all values in customers.created_at are in range` | [] |
| 4 | orders_id_not_null | not_null | error | pass | 0 | `no NULL values in orders.id` | [] |
| 5 | orders_status_accepted | accepted_values | error | fail | 1 | `1 row not in the accepted list` | `[{"status": "pendig"}]` |
| 6 | orders_total_in_range | in_range | error | fail | 1 | `1 row outside the allowed range (min 0)` | `[{"total": -10.0}]` |
| 7 | orders_customer_fk | foreign_key | error | fail | 1 | `1 row has orders.customer_id values missing from customers.id` | `[{"customer_id": 99}]` |
| 8 | orders_order_date_not_future | in_range | error | fail | 1 | `1 row outside the allowed range (max T)` (T = today, e.g. `2026-12-27`) | `[{"order_date": "T+7"}]` (the seeded date) |
| 9 | orders_row_count | row_count | error | pass | null | `table orders has 9 rows` | [] |
| 10 | orders_coupon_format | regex_match | warning | fail | 1 | `1 row does not match the pattern` | `[{"coupon_code": "ab-1"}]` |
| 11 | orders_shipped_positive | custom_sql | error | fail | 1 | `query returned 1 row` | `[{"id": 9, "status": "shipped", "total": 0.0}]` |

Summary: `{"total": 11, "passed": 4, "failed": 6, "warnings": 1, "errors": 0}`. Exit code: 1.

Check 10 has `severity = "warning"`; check 11 has `description = "A shipped order must have a positive total."`. All other checks have `description = ""`.

---

## 18. Test requirements

Use `pytest`. Every test builds its own databases in `tmp_path`; never depend on `examples/shop.db` except in the CLI example test, which builds the DB by running the seed logic in a temp copy (import `examples/seed.py` as a module or call it with `subprocess`). Tests must pass on Windows and Linux, in any order, with no network, and in under 30 seconds.

### 18.1 `conftest.py` helpers

- `make_db(tmp_path, rows_by_table) -> str`: creates a SQLite file with the given tables (dict: table name → (create_statement, rows)).
- `write_rules(tmp_path, text) -> str`: writes a `.toml` file and returns its path.
- `run_cli(args, cwd) -> (exit_code, stdout, stderr)`: calls the click command through `click.testing.CliRunner` (or `subprocess` for socket tests) and returns captured output.
- `freeze_today(monkeypatch, date_str)` helper passes `today=` to `run_checks`.

### 18.2 `test_config.py` (minimum cases)

1. Appendix A file loads: 11 checks, settings defaults (30, 3, 60), check #10 severity `warning`, check #11 description text.
2. Minimal valid file (`schema_version = 1` + one `not_null` check) loads; defaults applied; `timeout_seconds is None`; `description == ""`; `index == 1`.
3. Missing `schema_version` → message contains `top level: missing required key 'schema_version'`.
4. `schema_version = 2` → `top level: unsupported schema_version 2 (expected 1)`.
5. Unknown top-level key `check` → suggestion `did you mean 'checks'?`.
6. Empty `checks = []` → `top level: checks: must contain at least one check`.
7. Unknown rule type `not_nul` → `unknown rule type 'not_nul' (did you mean 'not_null'?)`.
8. Unknown key `colum` in a `not_null` check → `unknown key 'colum' (did you mean 'column'?)`, prefixed with `check #1 ("..."):`.
9. Missing required key `column` → `check #1 ("..."): missing required key 'column'`.
10. Duplicate check names → second one reports `duplicate check name`.
11. Bad name `"has space"` → `check #1: 'name' must match ^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$` (no name in the prefix); bad table identifier `"orders; DROP TABLE orders"` → identifier message with the `check #1 ("<name>"):` prefix.
12. `severity = "fatal"` → `'severity' must be 'error' or 'warning'`; wrong types (string where int expected, bool where int expected) → error; `description` of 501 characters → `'description' must be at most 500 characters`.
13. `timeout_seconds = 0` and `601` → range error; `settings.sample_limit = 21` → range error; `max_value_length = 5` → range error.
14. `accepted_values`: empty `values`; 501 items (`at most 500`); `values = "a"` (not array); `values = [1, nan]` → finite-number message; `in_range` with `min = nan` → finite-number message → each correct message.
15. `in_range`: no bounds; `min = "2026-01-01"` with `max = 10` (mixed); `min = 5, max = 1`; `min = "2026-02-30"` (not a calendar date) → each correct message.
16. `unique`: both `column` and `columns`; `columns = ["a"]`; `columns` with duplicates; 11 items → each correct message.
17. `regex_match`: `pattern = "("` → invalid regex message; `mode = "partial"` → error.
18. `row_count`: `min = -1`; `max = "5"` → errors; no bounds → error.
19. `custom_sql`: empty string; `sql = "DELETE FROM orders"` → `'sql' must start with SELECT or WITH`; `sql = "select 1"` and `sql = "WITH x AS (SELECT 1) SELECT * FROM x"` are accepted (proves the ignore-case regex compiles); `sql = "SELECT 1;"` normalizes to `SELECT 1`; > 10000 chars → error; `table` key present → unknown key error.
20. Multiple problems in one file → all reported, in file order.
21. TOML syntax error → `RulesFileError` message includes `line`.
22. Missing rules file → `RulesFileError("rules file not found: ...")`.
23. `allow_null = "yes"` → `'allow_null' must be true or false`.

### 18.3 `test_rules.py` (minimum cases)

For each rule type: one pass, one fail, exact `failures`, exact message, exact samples. Plus:

- `not_null`: empty table passes; NULL-only column fails with all rows.
- `unique`: single column; composite of 2; NULL keys skipped; two duplicate groups with different counts (check `failures` = rows in groups, message group count, samples ordered by occurrences desc); key column literally named `occurrences` → second key becomes `occurrences_2`.
- `accepted_values`: `allow_null` default skips NULL; `allow_null = false` counts NULL rows and samples include `None`; numeric and boolean values; string with quotes and semicolons is a literal (SEC-3).
- `in_range`: min only, max only, both; numeric bounds; date bounds with `today` (passes for `today`, fails for `today + 1 day` using `today=` hook); `allow_null` default and false; message bound text exact.
- `foreign_key`: pass, fail, NULL child ignored, duplicate orphan values give distinct samples but failure count counts rows, self-reference works, view as `ref_table` works.
- `row_count`: pass with min only, max only, both; fail below min and above max; `failures is None`; samples empty; expectation text exact.
- `regex_match`: full vs search; non-string values converted with `str()`; NULL skipped by default; `allow_null = false` adds NULL count and a `None` sample first; pattern with no matches; samples in scan order.
- `custom_sql`: `SELECT` returning rows; `WITH ... SELECT`; trailing `;` handled by validation; query returning a duplicate column name (dedupe `_2`); statement that tries `INSERT` → `invalid_sql` error at engine level (tested in `test_security.py`); `ORDER BY ... LIMIT` inside the user SQL works.

### 18.4 `test_security.py`

Every SEC row in Section 14 with a "Required test" entry is one or more tests here. Test names start with `test_sec_`. Required list:

- `test_sec_1_db_unchanged`: sha256 of the DB file is equal before and after a full run.
- `test_sec_1_missing_db_not_created`.
- `test_sec_1_wal_no_sidecars`: create a WAL-mode database (`PRAGMA journal_mode=WAL`, create a table, insert, close cleanly), assert the folder holds only the database file; run the checks; assert the folder still holds only the database file and the results are correct.
- `test_sec_2_writes_blocked_parametrized`: each blocked statement from SEC-2 raises `sqlite3.Error` through `db.conn.execute(...)`; the fixture database has at least one index so that `REINDEX <index_name>` reaches the authorizer; `SELECT 1` and a `WITH RECURSIVE` query succeed.
- `test_sec_2_custom_sql_write_is_error_status`: rules file with `sql = "INSERT INTO ..."` → fails validation; `sql = "SELECT 1; DROP TABLE orders"` → validation error (starts with SELECT, so it passes validation, runs, and) status `error`, `invalid_sql`, exit 2, DB unchanged.
- `test_sec_3_value_binding`, `test_sec_3_identifier_rejected`.
- `test_sec_4_forbidden_imports`: read every `.py` file under `src/dcheck/` and assert none of `eval(`, `exec(`, `pickle`, `importlib`, `subprocess`, `os.system`, `socket`, `urllib`, `http.client`, `requests` appears.
- `test_sec_5_no_network`: monkeypatch `socket.socket.connect` and `socket.create_connection` to raise `AssertionError`; run the example rules in-process; assert exit code 1 (normal result) and the monkeypatch was never triggered.
- `test_sec_6_timeout_custom_sql`, `test_sec_6_timeout_regex`: as described in SEC-6.
- `test_sec_7_limits`: validation boundary tests for each limit.
- `test_sec_8_control_chars_escaped`: text and JSON outputs contain `\\x1B` and never a raw `\x1b` byte; text output is ASCII (`out.isascii()`).
- `test_sec_9_only_requested_file_written`: folder listing unchanged after `run`; only the `--output` file appears when requested.
- `test_sec_12_no_traceback`: a rule class raising `RuntimeError("boom")` (monkeypatched into the registry) → other checks still run; result `error_kind == "internal_error"`, message starts `internal error: RuntimeError: boom`; CLI stderr has no `Traceback`.

### 18.5 `test_engine.py`

- Results come in file order; summary counts match Section 11.6.
- Exit code rules: all pass → 0; one warning fail → 0; one error-severity fail → 1; one error status + one error fail → 2; error status on a warning check → 2.
- Timeout precedence: check > CLI > settings (test with a slow rule and small limits, or inspect the computed limit via a helper).
- `--samples` override changes the effective sample limit (pass `samples=0` → samples `[]` even on failure).
- Preflight: missing table → `missing_table` and other checks still run; missing column → `missing_column`; case-insensitive table/column names accepted; views accepted.
- `today` hook: resolved bounds use the passed date.
- Passing check has `samples == []` and `error_kind is None`.
- Result `duration_ms` is an int ≥ 0; report `duration_ms` is an int ≥ 0.
- `started_at` matches `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`.

### 18.6 `test_report.py`

- Text rendering matches the layout rules: header line, blank line, header row, aligned columns, sample block, blank line, summary line, single trailing newline. Compare full strings for a small report built by hand (pass, fail-with-samples, error rows).
- `quiet=True`: no header, no PASS rows, header row omitted when nothing to show, summary still printed. When nothing is shown, the output is exactly the summary line plus one newline (no leading blank line).
- Summary wording: `1 warning` / `2 warnings`; seconds with two decimals.
- Sample value formatting: string quoted and ASCII-escaped (`"Jos\u00e9"`), `None` → `NULL`, numbers plain.
- Truncation: 60-char default; a 100-char string becomes 57 chars + `...`; a 10-char limit keeps exactly 10.
- Non-finite floats: text shows `"Infinity"`; JSON has the string `"Infinity"`, never bare `Infinity`/`NaN` (assert `json.loads` succeeds).
- Blob value → `"<blob 3 bytes>"`.
- JSON: parse output; assert exact key sets at every level and exact key order (`list(obj.keys())`); assert `schema_version == 1`; assert valid strict JSON.
- `
` inside error text collapses to one space in `clean_message`; output capped at 500 chars.

### 18.7 `test_cli.py`

- `dcheck --version` → `dcheck 0.1.0`, exit 0.
- `dcheck` (no args) → help on stdout, exit 0.
- `dcheck run --help` lists all eight options with help text.
- Example run (temp copy of the seed DB + Appendix A): exit 1; JSON parses; summary equals Section 17.3; check order and messages equal Section 17.3; text output contains `PASS`, `FAIL`, `Summary: 4 passed, 6 failed, 1 warning, 0 errors in `.
- All-pass rules file → exit 0, text summary `Summary: 2 passed, 0 failed, 0 warnings, 0 errors in `.
- Warnings-only failure → exit 0; text contains `1 warning`.
- Missing DB → stderr `ERROR: database file not found: `, exit 2.
- Missing rules file → stderr `ERROR: rules file not found: `, exit 2.
- Invalid rules file → the `  - ` list on stderr, exit 2; stdout is empty.
- `--format xml` → click usage error, exit 2.
- `--samples 0` → no `samples:` line in text; failing checks still listed.
- `--quiet` → no PASS lines, summary present, exit code unchanged (1).
- `--quiet --format json` → JSON is complete (quiet ignored).
- `--quiet` on an all-pass rules file → stdout is only the summary line (no leading blank line), exit 0.
- `--output report.json --format json` → stdout `Report written to {path}`; file parses; no ANSI codes.
- `--output` to a non-existent folder → `ERROR: cannot write report to `, exit 2.
- `--no-color` and `NO_COLOR=1` → no `\x1b` in stdout even under a fake TTY.
- `validate` valid → `OK: 11 checks`, exit 0; invalid → exit 2; `OK: 1 check` for one check.
- `rules` → exact 8 lines in alphabetical order with the exact summaries from Section 13.4.
- `init` → creates file, `Created dcheck.toml`; second run without `--force` → exit 2 with message; with `--force` → exit 0; the created file passes `validate` (`OK: 11 checks`).
- `--db` and `--rules` paths with spaces work.
- A rules file with a check whose table is missing → error row, other checks shown, exit 2.

### 18.8 Rule-extension test

- `test_add_rule_few_lines` in `test_rules.py`: copy the Appendix D `lowercase` class into the test, register it in a copy of the registry (do not import it into the package), and show it works with `validate` + `run` in under 40 lines of test code. This proves Section 7.7.

---

## 19. Work packages

Do them in order. Each package ends with passing tests for that package only.

### WP-0 — Scaffold
- Files: `pyproject.toml` (Appendix C), `.gitignore`, `src/dcheck/__init__.py`, `src/dcheck/__main__.py`, `src/dcheck/cli.py` (minimal group with `--version` only), empty `tests/`.
- Done when: `python -m venv .venv`, `pip install -e ".[dev]"`, `dcheck --version` prints `dcheck 0.1.0`, `python -m dcheck --version` prints the same, `pytest -q` runs.
- Windows note: activate with `.venv\Scripts\activate`; macOS/Linux: `source .venv/bin/activate`.

### WP-1 — Errors, models, config
- Files: `errors.py`, `models.py`, `config.py`, `rules/base.py`, `rules/__init__.py` (imports only the modules that exist so far), `tests/conftest.py`, `tests/test_config.py` (the rule-specific validation cases may be added in WP-3).
- Done when all `test_config.py` cases pass. Rule-specific validation comes with WP-3, so stub rule classes may be used only inside tests, never in `src/`.

### WP-2 — Database layer
- Files: `database.py`, `tests/test_security.py` (SEC-1, SEC-2, SEC-5 helpers, SEC-6 database-level tests).
- Done when: all SEC-1/SEC-2 tests pass, `pragma_table_info(?)` works with the authorizer installed, timeout on an infinite recursive CTE raises `QueryTimeout`.

### WP-3 — Rules
- Files: all 8 files in `rules/`, final `rules/__init__.py`, `tests/test_rules.py`.
- Done when: every `test_rules.py` case passes; every rule validates its own fields with the exact messages in Section 10.

### WP-4 — Engine and report
- Files: `engine.py`, `report.py`, `tests/test_engine.py`, `tests/test_report.py`.
- Done when: engine and report tests pass.

### WP-5 — CLI
- Files: `cli.py` (all commands), `tests/test_cli.py` (except the example test that needs WP-6), remaining `tests/test_security.py` cases.
- Done when: all CLI tests not needing the example pass; `dcheck rules`, `dcheck init`, `dcheck validate` behave as in Section 13.

### WP-6 — Examples
- Files: `examples/seed.py`, `examples/dcheck.toml` (Appendix A), `tests/test_cli.py` example test.
- Done when: seed runs; example run gives the exact results in Section 17.3; `pytest -q` is fully green.

### WP-7 — README and final check
- Files: `README.md` (Section 21).
- Done when every item in Section 20 is checked.

---

## 20. Definition of done

Run these from the repo root with the virtual environment active. Report the observed output of each step.

| # | Command | Expected |
|---|---|---|
| 1 | `pip install -e ".[dev]"` | installs `dcheck` and `click`, `pytest` available |
| 2 | `python -m compileall -q src examples` | exit 0, no output |
| 3 | `pytest -q` | all tests pass, 0 failed, 0 skipped, under 30 s |
| 4 | `python examples/seed.py --force` | `Created ... (5 customers, 9 orders)` |
| 5 | `dcheck validate --rules examples/dcheck.toml` | `OK: 11 checks`, exit 0 |
| 6 | `dcheck rules` | 8 lines in alphabetical order (Section 13.4), exit 0 |
| 7 | `dcheck run --db examples/shop.db --rules examples/dcheck.toml` | text report like Appendix B; last line `Summary: 4 passed, 6 failed, 1 warning, 0 errors in X.XX s`; exit 1 |
| 8 | `dcheck run --db examples/shop.db --rules examples/dcheck.toml --format json > report.json` (then delete `report.json`) | exit 1; `summary` equals Section 17.3; file is strict JSON |
| 9 | `dcheck run --db missing.db --rules examples/dcheck.toml` | `ERROR: database file not found: missing.db`, exit 2; `missing.db` not created |
| 10 | `git status` (if git is used) | no `examples/shop.db`, no `.venv`, no caches listed |

Also verify by reading the code: every row of Section 14 has an implementation and a `test_sec_` test. No file outside the layout in Section 6 exists (except tool caches).

---

## 21. README requirements

`README.md`, at most 200 lines. Sections, in this order:

1. **Title and one line:** `dcheck — data-quality checks for SQLite databases. Read-only, rules in TOML.`
2. **What it does:** 3 bullets (8 rule types, pass/fail report with samples, JSON output and exit codes for CI).
3. **Quick start:** install, seed, validate, run (4 command lines, POSIX and Windows activate note).
4. **Example output:** a short fenced text block (from Appendix B, trimmed to 3–4 checks plus `...`).
5. **Rule types:** table with type, one-line summary, and one example TOML snippet of 3–4 lines (show `in_range` with `max = "today"` for "no dates in the future").
6. **Rules file:** short mention of the `schema_version` rule and `[settings]` keys; state that `dcheck validate` checks a file without a database. Link to this spec if the user keeps it in the repo.
7. **CLI reference:** table of the 4 commands and the `run` options, plus the exit code table (0/1/2/130).
8. **Security:** 5 bullets: read-only open; SQLite authorizer blocks every write; timeouts on every check; no network; no code from the rules file (TOML data only). Mention that sample values are truncated, control characters are escaped, and reports can be shared.
9. **Limits:** SQLite only; rules file is trusted; one table per check; dates compared as ISO text (for timestamps use `custom_sql` with `datetime('now')`); NULL handling summary (Section 10.9 table); the database's own indexes decide speed.
10. **Add a new rule:** the Appendix D code plus the 2 lines that register it.
11. **Development:** venv, `pip install -e ".[dev]"`, `pytest -q`, seed, example run.
12. **Decisions:** any choices made under Section 1 item 6 (empty when none).

Do not add badges, screenshots, a license file, a changelog, CI config, or a contributing guide.

---

## 22. Change policy for agents

- Do not add files, options, rule types, settings, or output fields that this document does not list. Tests in Section 18 are required; other tests are allowed only if they test something this document requires.
- Do not rename anything. Names in this document are final.
- Do not "improve" the output format, messages, or exit codes. Tests depend on them.
- Do not add dependencies. `click` is the only runtime dependency.
- Keep all source files ASCII. No emoji in code, tests, help text, or output.
- If a required behavior is impossible as written, implement the closest behavior that keeps every listed test passing the spirit of the requirement, and record the deviation under README "Decisions".

---

## Appendix A — `examples/dcheck.toml` (exact content)

```toml
schema_version = 1

[settings]
timeout_seconds = 30
sample_limit = 3
max_value_length = 60

[[checks]]
name = "customers_id_not_null"
type = "not_null"
table = "customers"
column = "id"

[[checks]]
name = "customers_email_unique"
type = "unique"
table = "customers"
column = "email"

[[checks]]
name = "customers_created_not_future"
type = "in_range"
table = "customers"
column = "created_at"
max = "today"

[[checks]]
name = "orders_id_not_null"
type = "not_null"
table = "orders"
column = "id"

[[checks]]
name = "orders_status_accepted"
type = "accepted_values"
table = "orders"
column = "status"
values = ["pending", "paid", "shipped", "cancelled"]

[[checks]]
name = "orders_total_in_range"
type = "in_range"
table = "orders"
column = "total"
min = 0

[[checks]]
name = "orders_customer_fk"
type = "foreign_key"
table = "orders"
column = "customer_id"
ref_table = "customers"
ref_column = "id"

[[checks]]
name = "orders_order_date_not_future"
type = "in_range"
table = "orders"
column = "order_date"
max = "today"

[[checks]]
name = "orders_row_count"
type = "row_count"
table = "orders"
min = 1

[[checks]]
name = "orders_coupon_format"
type = "regex_match"
table = "orders"
column = "coupon_code"
pattern = "^[A-Z0-9]{4,10}$"
severity = "warning"

[[checks]]
name = "orders_shipped_positive"
type = "custom_sql"
description = "A shipped order must have a positive total."
sql = "SELECT id, status, total FROM orders WHERE status = 'shipped' AND total <= 0"
```

---

## Appendix B — Expected text output for the example

Run on 2026-12-27 (the two dates come from the run date: `T` and `T+7`). Column spacing follows Section 12.2.

```
dcheck 0.1.0 | database: examples/shop.db | rules: examples/dcheck.toml

Status  Check                         Severity  Message
PASS    customers_id_not_null         error     no NULL values in customers.id
FAIL    customers_email_unique        error     2 rows share 1 duplicate value in customers.email
    samples:
      email = "ana@example.com", occurrences = 2
PASS    customers_created_not_future  error     all values in customers.created_at are in range
PASS    orders_id_not_null            error     no NULL values in orders.id
FAIL    orders_status_accepted        error     1 row not in the accepted list
    samples:
      status = "pendig"
FAIL    orders_total_in_range         error     1 row outside the allowed range (min 0)
    samples:
      total = -10.0
FAIL    orders_customer_fk            error     1 row has orders.customer_id values missing from customers.id
    samples:
      customer_id = 99
FAIL    orders_order_date_not_future  error     1 row outside the allowed range (max 2026-12-27)
    samples:
      order_date = "2027-01-03"
PASS    orders_row_count              error     table orders has 9 rows
FAIL    orders_coupon_format          warning   1 row does not match the pattern
    samples:
      coupon_code = "ab-1"
FAIL    orders_shipped_positive       error     query returned 1 row
    samples:
      id = 9, status = "shipped", total = 0.0

Summary: 4 passed, 6 failed, 1 warning, 0 errors in 0.04 s
```

---

## Appendix C — `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "dcheck"
version = "0.1.0"
description = "Read-only data quality checks for SQLite databases."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "click>=8.1,<9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8,<9",
]

[project.scripts]
dcheck = "dcheck.cli:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`src/dcheck/__init__.py` contains only `__version__ = "0.1.0"`. `src/dcheck/__main__.py` contains:

```python
from .cli import main

if __name__ == "__main__":
    main()
```

`cli.main` is the click group object (callable).

---

## Appendix D — Adding a rule in one file: the `lowercase` example

This file is NOT part of the release. It documents the extension contract and is used in the Section 18.8 test.

```python
# src/dcheck/rules/lowercase.py  (example only: do not ship)
from typing import Any, ClassVar

from ..database import Database, is_identifier, q
from ..errors import ConfigError
from ..models import CheckDef, RuleOutcome, RunContext
from .base import Rule, register


@register
class LowercaseRule(Rule):
    type: ClassVar[str] = "lowercase"
    summary: ClassVar[str] = "All values in a text column must be lowercase."
    fields: ClassVar[frozenset[str]] = frozenset()

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        col = raw.get("column")
        if not isinstance(col, str) or not is_identifier(col):
            raise ConfigError([
                "'column' is required and must be a valid identifier "
                "(letters, digits, underscore; must not start with a digit)"
            ])
        return {"column": col}

    @classmethod
    def targets(cls, check: CheckDef) -> list[tuple[str, str | None]]:
        return [(check.table, check.params["column"])]

    def run(self, db: Database, check: CheckDef, ctx: RunContext) -> RuleOutcome:
        t = q(check.table)
        c = q(check.params["column"])
        where = f"{c} IS NOT NULL AND {c} <> lower({c})"
        n = db.scalar(f"SELECT COUNT(*) FROM {t} WHERE {where}")
        samples = []
        if n and ctx.sample_limit > 0:
            samples = db.rows(f"SELECT {c} FROM {t} WHERE {where} ORDER BY {c} LIMIT ?", [ctx.sample_limit])
        if n:
            return RuleOutcome(False, n, f"{n} row(s) are not lowercase", samples)
        return RuleOutcome(True, 0, f"all values in {check.table}.{check.params['column']} are lowercase", [])
```

Register it by adding `from . import lowercase  # noqa: F401` to `rules/__init__.py` (one line). That is the whole extension: 1 file + 1 import. Note the summary attribute is required on every rule class (Section 13.4 uses it).

