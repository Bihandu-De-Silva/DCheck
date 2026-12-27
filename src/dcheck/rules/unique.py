"""The `unique` rule (spec Section 10.2)."""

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
class UniqueRule(Rule):
    type = "unique"
    summary = "Column (or column set) must not repeat."
    fields = frozenset({"column", "columns"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        has_column = "column" in raw
        has_columns = "columns" in raw
        if has_column == has_columns:
            raise ConfigError(
                ["exactly one of 'column' or 'columns' is required"]
            )

        if has_column:
            column = raw["column"]
            if not isinstance(column, str):
                raise ConfigError(["'column' must be a string"])
            if not is_identifier(column):
                raise ConfigError([IDENTIFIER_MESSAGE.format("column")])
            return {"columns": [column]}

        columns = raw["columns"]
        if not isinstance(columns, list):
            raise ConfigError(["'columns' must be an array"])
        problems: list[str] = []
        if len(columns) < 2:
            problems.append("'columns' must contain at least 2 items")
        if len(columns) > 10:
            problems.append("'columns' must contain at most 10 items")
        strings = [item for item in columns if isinstance(item, str)]
        if len(set(strings)) != len(strings):
            problems.append("'columns' must not contain duplicates")
        for item in columns:
            if not isinstance(item, str) or not is_identifier(item):
                problems.append(IDENTIFIER_MESSAGE.format("columns"))
        if problems:
            raise ConfigError(problems)
        return {"columns": list(columns)}

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return [(check.table, column) for column in check.params["columns"]]

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        table_name = check.table
        columns = check.params["columns"]
        table = q(table_name)
        cols_text = ", ".join(columns)
        key_list = ", ".join(q(column) for column in columns)
        nonnull = " AND ".join(f"{q(column)} IS NOT NULL" for column in columns)

        counts = db.rows(
            "SELECT COUNT(*) AS duplicate_groups, "
            "COALESCE(SUM(cnt), 0) AS failing_rows "
            f"FROM (SELECT COUNT(*) AS cnt FROM {table} WHERE {nonnull} "
            f"GROUP BY {key_list} HAVING COUNT(*) > 1)"
        )
        row = counts[0] if counts else {"duplicate_groups": 0, "failing_rows": 0}
        groups = int(row["duplicate_groups"] or 0)
        failures = int(row["failing_rows"] or 0)
        passed = groups == 0

        samples: list[dict[str, Any]] = []
        if not passed and ctx.sample_limit > 0:
            samples = db.rows(
                f"SELECT {key_list}, COUNT(*) AS occurrences FROM {table} "
                f"WHERE {nonnull} GROUP BY {key_list} HAVING COUNT(*) > 1 "
                f"ORDER BY occurrences DESC, {key_list} LIMIT ?",
                (ctx.sample_limit,),
            )

        if passed:
            message = f"no duplicates in {table_name}.{cols_text}"
        else:
            message = (
                f"{_plural(failures, 'row')} share "
                f"{_plural(groups, 'duplicate value')} in "
                f"{table_name}.{cols_text}"
            )
        return RuleOutcome(passed, failures, message, samples)
