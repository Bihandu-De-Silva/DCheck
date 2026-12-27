"""The `accepted_values` rule (spec Section 10.3)."""

import math
from typing import TYPE_CHECKING, Any

from ..database import is_identifier, q
from ..errors import ConfigError
from ..models import RuleOutcome
from .base import Rule, register

if TYPE_CHECKING:
    from ..database import Database
    from ..models import CheckDef, RunContext

IDENTIFIER_MESSAGE = (
    "'{}' must be a valid identifier "
    "(letters, digits, underscore; must not start with a digit)"
)


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _is_scalar_value(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool))


@register
class AcceptedValuesRule(Rule):
    type = "accepted_values"
    summary = "Column values must be in a fixed list."
    fields = frozenset({"column", "values", "allow_null"})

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

        values: list[Any] | None = None
        if "values" not in raw:
            problems.append("missing required key 'values'")
        else:
            raw_values = raw["values"]
            if not isinstance(raw_values, list):
                problems.append("'values' must be an array")
            else:
                if len(raw_values) < 1:
                    problems.append("'values' must contain at least one item")
                if len(raw_values) > 500:
                    problems.append("'values' must contain at most 500 items")
                bad_type = False
                bad_finite = False
                for item in raw_values:
                    if isinstance(item, float) and not math.isfinite(item):
                        bad_finite = True
                    elif not _is_scalar_value(item):
                        bad_type = True
                if bad_type:
                    problems.append(
                        "'values' must contain only strings, numbers, or booleans"
                    )
                if bad_finite:
                    problems.append(
                        "'values' must contain only finite numbers"
                    )
                values = list(raw_values)

        allow_null = True
        if "allow_null" in raw:
            if not isinstance(raw["allow_null"], bool):
                problems.append("'allow_null' must be true or false")
            else:
                allow_null = raw["allow_null"]

        if problems:
            raise ConfigError(problems)
        return {"column": column, "values": values, "allow_null": allow_null}

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return [(check.table, check.params["column"])]

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        table_name = check.table
        column_name = check.params["column"]
        values = check.params["values"]
        allow_null = check.params["allow_null"]
        table = q(table_name)
        column = q(column_name)
        placeholders = ", ".join("?" for _ in values)

        if allow_null:
            condition = (
                f"{column} IS NOT NULL AND {column} NOT IN ({placeholders})"
            )
        else:
            condition = f"({column} IS NULL OR {column} NOT IN ({placeholders}))"

        params = list(values)
        failures = db.scalar(
            f"SELECT COUNT(*) FROM {table} WHERE {condition}", params
        )
        samples: list[dict[str, Any]] = []
        if failures and ctx.sample_limit > 0:
            samples = db.rows(
                f"SELECT {column} FROM {table} WHERE {condition} "
                f"ORDER BY {column} LIMIT ?",
                params + [ctx.sample_limit],
            )

        if failures == 0:
            message = f"all values in {table_name}.{column_name} are accepted"
        else:
            message = f"{_plural(failures, 'row')} not in the accepted list"
        return RuleOutcome(failures == 0, failures, message, samples)
