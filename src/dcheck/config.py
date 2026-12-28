"""Load and validate the dcheck rules file (TOML)."""

import re
import tomllib
from difflib import get_close_matches
from pathlib import Path
from typing import Any

from .database import is_identifier
from .errors import ConfigError, RulesFileError
from .models import CheckDef, RulesConfig, Settings
from .rules import RULES

TOP_LEVEL_KEYS = ("schema_version", "settings", "checks")
SETTINGS_LIMITS: dict[str, tuple[int, int]] = {
    "timeout_seconds": (1, 600),
    "sample_limit": (0, 20),
    "max_value_length": (10, 200),
}
COMMON_KEYS = ("name", "type", "severity", "description", "timeout_seconds")
_BASE_ALLOWED = frozenset(COMMON_KEYS) | {"table"}
_BASE_ALLOWED_SORTED = sorted(_BASE_ALLOWED)
NAME_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"
NAME_RE = re.compile(NAME_PATTERN)
IDENTIFIER_MESSAGE = (
    "'{}' must be a valid identifier "
    "(letters, digits, underscore; must not start with a digit)"
)


def _suggestion(key: str, allowed) -> str:
    matches = get_close_matches(key, allowed, n=1, cutoff=0.6)
    return f" (did you mean '{matches[0]}'?)" if matches else ""


def _validate_top_level(data: dict[str, Any], messages: list[str]) -> None:
    if "schema_version" not in data:
        messages.append("top level: missing required key 'schema_version'")
    else:
        version = data["schema_version"]
        if type(version) is not int:
            messages.append("top level: 'schema_version' must be an integer")
        elif version != 1:
            messages.append(
                f"top level: unsupported schema_version {version} (expected 1)"
            )

    for key in data:
        if key not in TOP_LEVEL_KEYS:
            messages.append(
                f"top level: unknown key '{key}'" + _suggestion(key, TOP_LEVEL_KEYS)
            )

    if "checks" not in data:
        messages.append("top level: missing required key 'checks'")
    else:
        checks = data["checks"]
        if not isinstance(checks, list) or not all(
            isinstance(entry, dict) for entry in checks
        ):
            messages.append("top level: 'checks' must be an array of tables")
        elif not checks:
            messages.append("top level: checks: must contain at least one check")


def _validate_settings(data: dict[str, Any], messages: list[str]) -> Settings:
    defaults = Settings()
    raw = data.get("settings")
    if raw is None:
        return defaults
    if not isinstance(raw, dict):
        messages.append("top level: 'settings' must be a table")
        return defaults

    values: dict[str, int] = {
        "timeout_seconds": defaults.timeout_seconds,
        "sample_limit": defaults.sample_limit,
        "max_value_length": defaults.max_value_length,
    }
    allowed = tuple(SETTINGS_LIMITS)
    for key, value in raw.items():
        if key not in SETTINGS_LIMITS:
            messages.append(
                f"settings.{key}: unknown key '{key}'" + _suggestion(key, allowed)
            )
            continue
        low, high = SETTINGS_LIMITS[key]
        if type(value) is not int:
            messages.append(f"settings.{key}: must be an integer")
        elif not low <= value <= high:
            messages.append(
                f"settings.{key}: must be an integer between "
                f"{low} and {high} (got {value})"
            )
        else:
            values[key] = value
    return Settings(**values)


def _validate_checks(
    raw_checks: list[dict[str, Any]], messages: list[str]
) -> list[CheckDef]:
    checks: list[CheckDef] = []
    seen_names: set[str] = set()
    rule_types = sorted(RULES)
    allowed_cache: dict[str, tuple[frozenset[str], list[str]]] = {}

    for index, raw in enumerate(raw_checks, start=1):
        problems: list[str] = []
        base = f"check #{index}"

        name = raw.get("name")
        name_valid = isinstance(name, str) and NAME_RE.fullmatch(name) is not None
        named = f'{base} ("{name}")' if name_valid else base

        def add(text: str, prefix: str = named) -> None:
            problems.append(f"{prefix}: {text}")

        # name
        if "name" not in raw:
            add("missing required key 'name'", base)
        elif not isinstance(name, str):
            add("'name' must be a string", base)
        elif not name_valid:
            add(f"'name' must match {NAME_PATTERN}", base)
        elif name in seen_names:
            add("duplicate check name")
        else:
            seen_names.add(name)

        # type
        rule_cls = None
        type_value = raw.get("type")
        type_ok = False
        if "type" not in raw:
            add("missing required key 'type'")
        elif not isinstance(type_value, str):
            add("'type' must be a string")
        elif type_value not in RULES:
            add(
                f"unknown rule type '{type_value}'"
                + _suggestion(type_value, rule_types)
            )
        else:
            type_ok = True
            rule_cls = RULES[type_value]

        # severity
        severity = "error"
        if "severity" in raw:
            value = raw["severity"]
            if not isinstance(value, str):
                add("'severity' must be a string")
            elif value not in ("error", "warning"):
                add("'severity' must be 'error' or 'warning'")
            else:
                severity = value

        # description
        description = ""
        if "description" in raw:
            value = raw["description"]
            if not isinstance(value, str):
                add("'description' must be a string")
            elif len(value) > 500:
                add("'description' must be at most 500 characters")
            else:
                description = value

        # timeout_seconds
        timeout_seconds = None
        if "timeout_seconds" in raw:
            value = raw["timeout_seconds"]
            if isinstance(value, bool) or not isinstance(value, int):
                add("'timeout_seconds' must be an integer")
            elif not 1 <= value <= 600:
                add(f"'timeout_seconds' must be between 1 and 600 (got {value})")
            else:
                timeout_seconds = value

        # table
        table = None
        is_custom_sql = type_ok and type_value == "custom_sql"
        if not is_custom_sql:
            if "table" not in raw:
                if type_ok:
                    add("missing required key 'table'")
            else:
                value = raw["table"]
                if not isinstance(value, str):
                    add("'table' must be a string")
                elif not is_identifier(value):
                    add(IDENTIFIER_MESSAGE.format("table"))
                else:
                    table = value

        # unknown keys
        if type_ok:
            cached = allowed_cache.get(type_value)
            if cached is None:
                allowed = set(COMMON_KEYS)
                if not is_custom_sql:
                    allowed.add("table")
                allowed |= set(rule_cls.fields)
                cached = (frozenset(allowed), sorted(allowed))
                allowed_cache[type_value] = cached
            allowed, allowed_sorted = cached
        else:
            allowed, allowed_sorted = _BASE_ALLOWED, _BASE_ALLOWED_SORTED
        for key in raw:
            if key not in allowed:
                add(f"unknown key '{key}'" + _suggestion(key, allowed_sorted))

        # rule-specific validation
        params: dict[str, Any] = {}
        if type_ok:
            try:
                params = rule_cls.validate(raw)
            except ConfigError as exc:
                for message in exc.messages:
                    add(message)

        messages.extend(problems)

        if not problems and name_valid and type_ok:
            checks.append(
                CheckDef(
                    index=index,
                    name=name,
                    type=type_value,
                    severity=severity,
                    description=description,
                    timeout_seconds=timeout_seconds,
                    table=table,
                    params=params,
                )
            )

    return checks


def load_rules_file(path: str) -> RulesConfig:
    """Load a rules file and validate the full schema.

    Raise RulesFileError when the file is missing or not valid TOML, and
    ConfigError with all collected messages when validation fails.
    """
    rules_path = Path(path)
    if not rules_path.is_file():
        raise RulesFileError(f"rules file not found: {path}")
    try:
        with rules_path.open("rb") as handle:
            data = tomllib.load(handle)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as exc:
        raise RulesFileError(f"{path}: {exc}") from exc

    messages: list[str] = []
    _validate_top_level(data, messages)
    settings = _validate_settings(data, messages)

    checks: list[CheckDef] = []
    raw_checks = data.get("checks")
    if (
        isinstance(raw_checks, list)
        and raw_checks
        and all(isinstance(entry, dict) for entry in raw_checks)
    ):
        checks = _validate_checks(raw_checks, messages)

    if messages:
        raise ConfigError(messages)
    return RulesConfig(settings=settings, checks=checks)
