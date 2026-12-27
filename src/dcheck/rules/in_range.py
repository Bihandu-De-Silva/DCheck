"""The `in_range` rule (spec Section 10.4)."""

import math
import re
from datetime import date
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
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _bound_kind(value: Any) -> str | None:
    """Return 'number', 'text' (ISO date or today), or None when invalid."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        if value == "today":
            return "text"
        if DATE_RE.fullmatch(value):
            try:
                date.fromisoformat(value)
            except ValueError:
                return None
            return "text"
        return None
    return None


@register
class InRangeRule(Rule):
    type = "in_range"
    summary = "Numbers or ISO dates must fall inside min/max bounds."
    fields = frozenset({"column", "min", "max", "allow_null"})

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

        if "min" not in raw and "max" not in raw:
            problems.append("'min' or 'max' is required")
        else:
            kinds: dict[str, str] = {}
            for key in ("min", "max"):
                if key not in raw:
                    continue
                value = raw[key]
                if isinstance(value, float) and not math.isfinite(value):
                    problems.append(f"'{key}' must be a finite number")
                    continue
                kind = _bound_kind(value)
                if kind is None:
                    problems.append(
                        f"'{key}' must be a number, an ISO date "
                        "(YYYY-MM-DD), or 'today'"
                    )
                else:
                    kinds[key] = kind
            if kinds.get("min") and kinds.get("max"):
                if kinds["min"] != kinds["max"]:
                    problems.append(
                        "min and max must both be numbers or both be dates"
                    )
                elif (
                    kinds["min"] == "number"
                    and raw["min"] > raw["max"]
                ):
                    problems.append("'min' must not be greater than 'max'")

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
            "min": raw.get("min"),
            "max": raw.get("max"),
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
        allow_null = check.params["allow_null"]
        table = q(table_name)
        column = q(column_name)

        resolved: dict[str, Any] = {}
        for key in ("min", "max"):
            value = check.params.get(key)
            if value is not None:
                resolved[key] = ctx.today if value == "today" else value

        parts: list[str] = []
        params: list[Any] = []
        boundary_text: list[str] = []
        if "min" in resolved:
            parts.append(f"{column} < ?")
            params.append(resolved["min"])
            boundary_text.append(f"min {resolved['min']}")
        if "max" in resolved:
            parts.append(f"{column} > ?")
            params.append(resolved["max"])
            boundary_text.append(f"max {resolved['max']}")
        outside = " OR ".join(parts)

        if allow_null:
            condition = f"{column} IS NOT NULL AND ({outside})"
        else:
            condition = f"({column} IS NULL OR {outside})"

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
            message = f"all values in {table_name}.{column_name} are in range"
        else:
            bounds = ", ".join(boundary_text)
            message = (
                f"{_plural(failures, 'row')} outside the allowed range "
                f"({bounds})"
            )
        return RuleOutcome(failures == 0, failures, message, samples)
