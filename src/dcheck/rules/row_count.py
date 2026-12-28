"""The `row_count` rule (spec Section 10.6)."""

from typing import TYPE_CHECKING, Any

from ..database import q
from ..errors import ConfigError
from ..models import RuleOutcome
from .base import Rule, register

if TYPE_CHECKING:
    from ..database import Database
    from ..models import CheckDef, RunContext


@register
class RowCountRule(Rule):
    type = "row_count"
    summary = "Table must have between min and max rows."
    fields = frozenset({"min", "max"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        problems: list[str] = []
        if "min" not in raw and "max" not in raw:
            problems.append("'min' or 'max' is required")
        bounds: dict[str, int | None] = {"min": None, "max": None}
        for key in ("min", "max"):
            if key not in raw:
                continue
            value = raw[key]
            if isinstance(value, bool) or not isinstance(value, int):
                problems.append(f"'{key}' must be an integer")
            elif value < 0:
                problems.append(f"'{key}' must not be negative")
            else:
                bounds[key] = value
        if (
            bounds["min"] is not None
            and bounds["max"] is not None
            and bounds["min"] > bounds["max"]
        ):
            problems.append("'min' must not be greater than 'max'")
        if problems:
            raise ConfigError(problems)
        return bounds

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return [(check.table, None)]

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        table_name = check.table
        min_rows = check.params.get("min")
        max_rows = check.params.get("max")
        n = db.scalar(f"SELECT COUNT(*) FROM {q(table_name)}")

        passed = (min_rows is None or n >= min_rows) and (
            max_rows is None or n <= max_rows
        )
        if min_rows is not None and max_rows is not None:
            expectation = f"between {min_rows} and {max_rows}"
        elif min_rows is not None:
            expectation = f"at least {min_rows}"
        else:
            expectation = f"at most {max_rows}"

        if passed:
            message = f"table {table_name} has {n} rows"
        else:
            message = (
                f"table {table_name} has {n} rows; expected {expectation}"
            )
        return RuleOutcome(passed, None, message, [])
