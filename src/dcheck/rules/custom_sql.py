"""The `custom_sql` rule (spec Section 10.8)."""

import re
from typing import TYPE_CHECKING, Any

from ..errors import ConfigError
from ..models import RuleOutcome
from .base import Rule, register

if TYPE_CHECKING:
    from ..database import Database
    from ..models import CheckDef, RunContext

_START_RE = re.compile(r"(?i)^(select|with)\b")


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


@register
class CustomSqlRule(Rule):
    type = "custom_sql"
    summary = "Your own SELECT query. Each returned row is a failure."
    fields = frozenset({"sql"})

    @classmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        if "sql" not in raw:
            raise ConfigError(["missing required key 'sql'"])
        sql = raw["sql"]
        if not isinstance(sql, str):
            raise ConfigError(["'sql' must be a string"])

        s = sql.strip()
        if s.endswith(";"):
            s = s[:-1].strip()

        problems: list[str] = []
        if not s:
            problems.append("'sql' must not be empty")
        elif len(s) > 10000:
            problems.append("'sql' must be at most 10000 characters")
        elif _START_RE.match(s) is None:
            problems.append("'sql' must start with SELECT or WITH")
        if problems:
            raise ConfigError(problems)
        return {"sql": s}

    @classmethod
    def targets(cls, check: "CheckDef") -> list[tuple[str, str | None]]:
        return []

    def run(
        self, db: "Database", check: "CheckDef", ctx: "RunContext"
    ) -> RuleOutcome:
        sql = check.params["sql"]
        failures = db.scalar(
            "SELECT COUNT(*) FROM (\n" + sql + "\n) AS _dcheck"
        )
        samples: list[dict[str, Any]] = []
        if failures and ctx.sample_limit > 0:
            samples = db.rows(
                "SELECT * FROM (\n" + sql + "\n) AS _dcheck LIMIT ?",
                [ctx.sample_limit],
            )

        if failures == 0:
            message = "query returned no rows"
        else:
            message = f"query returned {_plural(failures, 'row')}"
        return RuleOutcome(failures == 0, failures, message, samples)
