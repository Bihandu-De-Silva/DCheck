# dcheck — data-quality checks for SQLite databases. Read-only, rules in TOML.

## What it does

- Runs 8 built-in rule types against a SQLite database, with rules kept in one TOML file.
- Prints a pass/fail report with up to 3 sample rows per failing check, as text or JSON.
- Gives stable exit codes for CI (0, 1, 2, 130) and never changes the database.

## Quick start

```sh
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python examples/seed.py
dcheck validate --rules examples/dcheck.toml
dcheck run --db examples/shop.db --rules examples/dcheck.toml
```

## Example output

```text
dcheck 0.1.0 | database: examples/shop.db | rules: examples/dcheck.toml

Status  Check                         Severity  Message
PASS    customers_id_not_null         error     no NULL values in customers.id
FAIL    customers_email_unique        error     2 rows share 1 duplicate value in customers.email
    samples:
      email = "ana@example.com", occurrences = 2
PASS    customers_created_not_future  error     all values in customers.created_at are in range
...
Summary: 4 passed, 6 failed, 1 warning, 0 errors in 0.04 s
```

## Rule types

| Type | Summary |
|---|---|
| `not_null` | Column must not contain NULL. |
| `unique` | Column (or column set) must not repeat. |
| `accepted_values` | Column values must be in a fixed list. |
| `in_range` | Numbers or ISO dates must fall inside min/max bounds. |
| `foreign_key` | Every value must exist in another table's column. |
| `row_count` | Table must have between min and max rows. |
| `regex_match` | Text values must match a regular expression. |
| `custom_sql` | Your own SELECT query. Each returned row is a failure. |

Example: fail if an order date is in the future (`today` is the UTC date at run start).

```toml
[[checks]]
name = "orders_order_date_not_future"
type = "in_range"
table = "orders"
column = "order_date"
max = "today"
```

## Rules file

A rules file is TOML. `schema_version = 1` must be the first key, before `[settings]`
and `[[checks]]`. Optional `[settings]`: `timeout_seconds` (default 30, range 1..600),
`sample_limit` (default 3, range 0..20), `max_value_length` (default 60, range 10..200).

Each `[[checks]]` entry has a unique `name`, a `type`, and (except `custom_sql`) a
`table`. Optional keys: `severity` (`error` default, or `warning`), `description`,
`timeout_seconds`. Rule-specific keys are listed in `DCHECK_SPEC.md` Section 10.
Unknown keys and bad values give a message that names the check and key, with a
suggestion when a key is close (for example `colum` → `did you mean 'column'?`).

Run `dcheck validate --rules PATH` to check a rules file without a database.
See `DCHECK_SPEC.md` for the complete format and message rules.

## CLI reference

| Command | Purpose |
|---|---|
| `dcheck run --db PATH --rules PATH` | Run all checks and print a report. |
| `dcheck validate --rules PATH` | Check a rules file without a database. |
| `dcheck rules` | List the built-in rule types. |
| `dcheck init [--path PATH] [--force]` | Create a starter rules file (default `dcheck.toml`). |

`run` options: `--format text|json` (default `text`), `--samples N` (0..20, overrides
`settings.sample_limit`), `--timeout S` (1..600, overrides `settings.timeout_seconds`),
`--output PATH` (write to a file), `--no-color`, `--quiet` (text only: hide PASS rows).
Color is used only for a terminal, and never when `--no-color` or `NO_COLOR` is set.

| Exit code | Meaning |
|---|---|
| 0 | All checks passed, or only `warning` checks failed. |
| 1 | An `error`-severity check failed. |
| 2 | A check could not run (`error` status), or a usage, rules-file, or database problem. |
| 130 | Interrupted (Ctrl+C). |

## Security

- The database opens read-only (`mode=ro`); a missing file is never created.
- A deny-by-default SQLite authorizer blocks every write, schema change, attach, and
  unknown action. Values are always bound parameters; only validated identifiers are
  quoted into SQL.
- Every check has a hard time limit (SQLite progress handler), and `custom_sql` is
  wrapped as a subquery.
- No network access and no code from the rules file: TOML is parsed as data only.
- Sample values are truncated and control characters are escaped as `\xNN`; text and
  JSON reports are pure ASCII, so reports are safe to share in CI logs.

## Limits

- SQLite only. The rules file is trusted; the database is treated as untrusted data.
- One table per check (`custom_sql` has no table). Table and column names resolve
  case-insensitively, as in SQLite.
- Dates compare as ISO text `YYYY-MM-DD`. For timestamp columns, use `custom_sql`
  with SQLite `datetime('now')`. The UTC date for `today` is fixed for the whole run.
- `accepted_values` compares values with SQLite rules (column affinity and type order).
- The database's own indexes decide speed. `regex_match` scans rows one at a time.
- NULL handling:

| Rule type | Rows checked | `failures` counts | Samples |
|---|---|---|---|
| `not_null` | all | NULL rows | column values |
| `unique` | non-NULL keys (NULLs skipped) | rows in duplicate groups | key columns + `occurrences` |
| `accepted_values` | non-NULL by default; `allow_null = false` adds NULLs | rows not in list (+ NULL rows) | column values |
| `in_range` | non-NULL by default; `allow_null = false` adds NULLs | rows outside bounds (+ NULL rows) | column values |
| `foreign_key` | non-NULL child values | child rows with no parent | distinct child values |
| `row_count` | table | always `null` | none |
| `regex_match` | non-NULL by default; `allow_null = false` adds NULLs | rows not matching (+ NULL rows) | raw column values |
| `custom_sql` | query result | rows returned | query rows |

## Add a new rule

Create `src/dcheck/rules/lowercase.py`, decorate the class with `@register`, and add
`from . import lowercase  # noqa: F401` to `src/dcheck/rules/__init__.py`. No other
code changes are needed.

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
            raise ConfigError(["'column' is required and must be a valid identifier (letters, digits, underscore; must not start with a digit)"])
        return {"column": col}
    @classmethod
    def targets(cls, check: CheckDef) -> list[tuple[str, str | None]]:
        return [(check.table, check.params["column"])]
    def run(self, db: Database, check: CheckDef, ctx: RunContext) -> RuleOutcome:
        t, c = q(check.table), q(check.params["column"])
        where = f"{c} IS NOT NULL AND {c} <> lower({c})"
        n = db.scalar(f"SELECT COUNT(*) FROM {t} WHERE {where}")
        samples = []
        if n and ctx.sample_limit > 0:
            samples = db.rows(f"SELECT {c} FROM {t} WHERE {where} ORDER BY {c} LIMIT ?", [ctx.sample_limit])
        if n:
            return RuleOutcome(False, n, f"{n} row(s) are not lowercase", samples)
        return RuleOutcome(True, 0, f"all values in {check.table}.{check.params['column']} are lowercase", [])
```

The `@register` decorator and the one import line register the rule in `RULES`.

## Development

```sh
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
python examples/seed.py --force
dcheck run --db examples/shop.db --rules examples/dcheck.toml
```

Requirements: Python 3.11 or newer. Runtime dependency: `click`. Dev dependency: `pytest`.

## Decisions

- `not_null` allows the `column` key (`fields = frozenset({"column"})`). Section 10.1
  prints `frozenset()`, but Section 7.6 and the config tests need `column` to be allowed.
- `custom_sql` keeps sample keys from `cursor.description`, passed through
  `dedupe_names`. On SQLite 3.55, duplicate columns in a subquery are renamed by SQLite
  itself (`id`, `id:1`), so the result keys are `id` and `id:1`, not `id` and `id_2`.
- `regex_match` rejects an empty `pattern` with `'pattern' must not be empty`; the spec
  gives the 1..500 range but no message for the empty case.
