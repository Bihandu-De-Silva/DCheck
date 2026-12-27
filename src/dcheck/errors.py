"""Exception classes for dcheck."""


class DcheckError(Exception):
    """Base class for all dcheck errors."""


class RulesFileError(DcheckError):
    """The rules file is missing, unreadable, or not valid TOML."""


class ConfigError(DcheckError):
    """The rules file has one or more validation problems."""

    def __init__(self, messages: list[str]) -> None:
        super().__init__("; ".join(messages))
        self.messages = messages


class DatabaseOpenError(DcheckError):
    """The database is missing, not a file, cannot be opened, or not SQLite."""


class QueryTimeout(DcheckError):
    """A query or scan passed its deadline."""
