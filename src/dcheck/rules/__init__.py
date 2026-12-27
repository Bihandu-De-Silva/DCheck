"""Rule types and the rule registry."""

from .base import RULES, Rule, get_rule, register  # noqa: F401

# Rule modules are imported here as they arrive (issues #10 to #17) so that
# @register runs, for example:  from . import not_null  # noqa: F401
