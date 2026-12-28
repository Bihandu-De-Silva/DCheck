"""The `regex_match` rule (spec Section 10.7)."""

import re
from typing import TYPE_CHECKING, Any

from ..database import is_identifier, q
from ..errors import ConfigError, QueryTimeout
from ..models import RuleOutcome
from .base import Rule, register

if TYPE_CHECKING:
    from ..database import Database
    from ..models import CheckDef, RunContext

IDENTIFIER_MESSAGE = (
    "'{}' must be a valid identifier "
    "(letters, digits, underscore; must not start with a digit)"
)


@register
class RegexMatchRule(Rule):
    type = "regex_match"
    summary = "Text values must match a regular expression."
    fields = frozenset({"column", "pattern", "mode", "allow_null"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        problems: list[str] = []

        if "column" not in raw:
            problems.append("missing required key 'column'")
            column = None
        else:
            column = raw["column"]
            if not isinstance(column, str):
                problems.append("'column' must be a string")
            elif not is_identifier(column):
                problems.append(IDENTIFIER_MESSAGE.format("column"))

        pattern: str | None = None
        if "pattern" not in raw:
            problems.append("missing required key 'pattern'")
        else:
            raw_pattern = raw["pattern"]
            if not isinstance(raw_pattern, str):
                problems.append("'pattern' must be a string")
            elif len(raw_pattern) == 0:
                problems.append("'pattern' must not be empty")
            elif len(raw_pattern) > 500:
                problems.append("'pattern' must be at most 500 characters")
            else:
                try:
                    re.compile(raw_pattern)
                except re.error as exc:
                    problems.append(
                        "'pattern' is not a valid regular expression: "
                        f"{exc}"
                    )
                else:
                    pattern = raw_pattern

        mode = "full"
        if "mode" in raw:
            if raw["mode"] not in ("full", "search"):
                problems.append("'mode' must be 'full' or 'search'")
            else:
                mode = raw["mode"]

        allow_null = True
        if "allow_null" in raw:
            if not isinstance(raw["allow_null"], bool):
                problems.append("'allow_null' must be true or false")
            else:
                allow_null = raw["allow_null"]

        if problems:
            raise ConfigError(problems)
        return {
            "column": column,
            "pattern": pattern,
            "mode": mode,
            "allow_null": allow_null,
        }

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return [(check.table, check.params["column"])]

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        table_name = check.table
        column_name = check.params["column"]
        mode = check.params["mode"]
        allow_null = check.params["allow_null"]
        rx = re.compile(check.params["pattern"])
        matcher = rx.fullmatch if mode == "full" else rx.search
        table = q(table_name)
        column = q(column_name)

        failures = 0
        samples: list[dict[str, Any]] = []
        sample_limit = ctx.sample_limit
        time_exceeded = db.time_exceeded
        append_sample = samples.append
        if not allow_null:
            nulls = db.scalar(
                f"SELECT COUNT(*) FROM {table} WHERE {column} IS NULL"
            )
            failures += nulls
            if nulls > 0 and len(samples) < sample_limit:
                samples.append({column_name: None})

        for (value,) in db.stream(
            f"SELECT {column} FROM {table} WHERE {column} IS NOT NULL"
        ):
            if time_exceeded():
                raise QueryTimeout("query timed out")
            if isinstance(value, str):
                text = value
            elif isinstance(value, bytes):
                text = value.decode("utf-8", errors="replace")
            else:
                text = str(value)
            if matcher(text) is None:
                failures += 1
                if len(samples) < sample_limit:
                    append_sample({column_name: value})

        if failures == 0:
            message = f"all values in {table_name}.{column_name} match the pattern"
        elif failures == 1:
            message = "1 row does not match the pattern"
        else:
            message = f"{failures} rows do not match the pattern"
        return RuleOutcome(failures == 0, failures, message, samples)
