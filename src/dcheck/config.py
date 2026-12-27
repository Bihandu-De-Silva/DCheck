"""Load and validate the dcheck rules file (TOML)."""

import tomllib
from difflib import get_close_matches
from pathlib import Path
from typing import Any

from .errors import ConfigError, RulesFileError
from .models import CheckDef, RulesConfig, Settings

TOP_LEVEL_KEYS = ("schema_version", "settings", "checks")
SETTINGS_LIMITS: dict[str, tuple[int, int]] = {
    "timeout_seconds": (1, 600),
    "sample_limit": (0, 20),
    "max_value_length": (10, 200),
}


def _suggestion(key: str, allowed: tuple[str, ...]) -> str:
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


def load_rules_file(path: str) -> RulesConfig:
    """Load a rules file and validate the top level and settings.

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
    if messages:
        raise ConfigError(messages)

    checks: list[CheckDef] = []
    # Issue #6 validates each [[checks]] entry and builds CheckDef objects here.
    return RulesConfig(settings=settings, checks=checks)
