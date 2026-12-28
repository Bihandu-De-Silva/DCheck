"""The `foreign_key` rule (spec Section 10.5)."""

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


@register
class ForeignKeyRule(Rule):
    type = "foreign_key"
    summary = "Every value must exist in another table's column."
    fields = frozenset({"column", "ref_table", "ref_column"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        problems: list[str] = []
        params: dict[str, Any] = {}
        for key in ("column", "ref_table", "ref_column"):
            if key not in raw:
                problems.append(f"missing required key '{key}'")
                continue
            value = raw[key]
            if not isinstance(value, str):
                problems.append(f"'{key}' must be a string")
            elif not is_identifier(value):
                problems.append(IDENTIFIER_MESSAGE.format(key))
            else:
                params[key] = value
        if problems:
            raise ConfigError(problems)
        return params

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return [
            (check.table, check.params["column"]),
            (check.params["ref_table"], check.params["ref_column"]),
        ]

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        table_name = check.table
        column_name = check.params["column"]
        ref_table_name = check.params["ref_table"]
        ref_column_name = check.params["ref_column"]
        table = q(table_name)
        column = q(column_name)
        ref_table = q(ref_table_name)
        ref_column = q(ref_column_name)

        condition = (
            f"child.{column} IS NOT NULL AND NOT EXISTS "
            f"(SELECT 1 FROM {ref_table} AS parent "
            f"WHERE parent.{ref_column} = child.{column})"
        )
        failures = db.scalar(
            f"SELECT COUNT(*) FROM {table} AS child WHERE {condition}"
        )
        samples: list[dict[str, Any]] = []
        if failures and ctx.sample_limit > 0:
            samples = db.rows(
                f"SELECT DISTINCT child.{column} FROM {table} AS child "
                f"WHERE {condition} ORDER BY 1 LIMIT ?",
                [ctx.sample_limit],
            )

        if failures == 0:
            message = (
                f"all values in {table_name}.{column_name} exist in "
                f"{ref_table_name}.{ref_column_name}"
            )
        elif failures == 1:
            message = (
                f"1 row has {table_name}.{column_name} values missing from "
                f"{ref_table_name}.{ref_column_name}"
            )
        else:
            message = (
                f"{failures} rows have {table_name}.{column_name} values "
                f"missing from {ref_table_name}.{ref_column_name}"
            )
        return RuleOutcome(failures == 0, failures, message, samples)
