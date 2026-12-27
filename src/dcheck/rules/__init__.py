"""Rule types and the rule registry."""

from .base import RULES, Rule, get_rule, register  # noqa: F401
from . import not_null  # noqa: F401  (imports register the class)
