"""Rule base class and registry."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, ClassVar

from ..models import CheckDef, RuleOutcome, RunContext

if TYPE_CHECKING:
    from ..database import Database

RULES: dict[str, type["Rule"]] = {}


class Rule(ABC):
    """One rule type. Rule instances are stateless."""

    type: ClassVar[str]                 # unique rule type name
    summary: ClassVar[str]              # one-line description used by `dcheck rules`
    fields: ClassVar[frozenset[str]]    # extra TOML keys allowed besides common keys

    @classmethod
    @abstractmethod
    def validate(cls, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate rule-specific keys and return the normalized params.

        Raise ConfigError with a list of messages on any problem.
        """

    @classmethod
    def targets(cls, check: CheckDef) -> list[tuple[str, str | None]]:
        """Return the (table, column-or-None) pairs that must exist."""
        if check.table is None:
            return []
        return [(check.table, None)]

    @abstractmethod
    def run(self, db: "Database", check: CheckDef, ctx: RunContext) -> RuleOutcome:
        """Run the rule against the database and return the outcome."""


def register(cls: type[Rule]) -> type[Rule]:
    """Add cls to RULES under cls.type and return cls.

    Raise ValueError when the type is empty or already registered.
    """
    rule_type = getattr(cls, "type", "")
    if not isinstance(rule_type, str) or not rule_type:
        raise ValueError("rule class must set a non-empty 'type'")
    if rule_type in RULES:
        raise ValueError(f"rule type '{rule_type}' is already registered")
    RULES[rule_type] = cls
    return cls


def get_rule(rule_type: str) -> type[Rule]:
    """Return the rule class for rule_type. Raise KeyError when unknown."""
    return RULES[rule_type]
