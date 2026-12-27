"""The `not_null` rule (spec Section 10.1)."""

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


@register
class NotNullRule(Rule):
    type = "not_null"
    summary = "Column must not contain NULL."
    fields = frozenset({"column"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        if "column" not in raw:
            raise ConfigError(["missing required key 'column'"])
        column = raw["column"]
        if not isinstance(column, str):
            raise ConfigError(["'column' must be a string"])
        if not is_identifier(column):
            raise ConfigError([IDENTIFIER_MESSAGE.format("column")])
        return {"column": column}

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return [(check.table, check.params["column"])]

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        table_name = check.table
        column_name = check.params["column"]
        table = q(table_name)
        column = q(column_name)

        failures = db.scalar(f"SELECT COUNT(*) FROM {table} WHERE {column} IS NULL")
        samples: list[dict[str, Any]] = []
        if failures and ctx.sample_limit > 0:
            samples = db.rows(
                f"SELECT {column} FROM {table} WHERE {column} IS NULL "
                f"ORDER BY {column} LIMIT ?",
                (ctx.sample_limit,),
            )

        if failures == 0:
            message = f"no NULL values in {table_name}.{column_name}"
        else:
            message = (
                f"{_plural(failures, 'row')} with NULL in "
                f"{table_name}.{column_name}"
            )
        return RuleOutcome(failures == 0, failures, message, samples)
