"""Dataclasses shared by dcheck."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Settings:
    timeout_seconds: int = 30
    sample_limit: int = 3
    max_value_length: int = 60


@dataclass(frozen=True)
class CheckDef:
    index: int
    name: str
    type: str
    severity: str
    description: str
    timeout_seconds: int | None
    table: str | None
    params: dict[str, Any]


@dataclass(frozen=True)
class RunContext:
    today: str
    sample_limit: int


@dataclass
class RuleOutcome:
    passed: bool
    failures: int | None
    message: str
    samples: list[dict[str, Any]]


@dataclass
class CheckResult:
    name: str
    type: str
    severity: str
    description: str
    table: str | None
    status: str
    failures: int | None
    message: str
    samples: list[dict[str, Any]]
    error_kind: str | None
    duration_ms: int


@dataclass
class RunReport:
    database: str
    rules_file: str
    started_at: str
    duration_ms: int
    results: list[CheckResult]

    @property
    def summary(self) -> dict[str, int]:
        passed = failed = warnings = errors = 0
        for result in self.results:
            if result.status == "pass":
                passed += 1
            elif result.status == "fail":
                if result.severity == "warning":
                    warnings += 1
                else:
                    failed += 1
            elif result.status == "error":
                errors += 1
        return {
            "total": len(self.results),
            "passed": passed,
            "failed": failed,
            "warnings": warnings,
            "errors": errors,
        }

    @property
    def exit_code(self) -> int:
        summary = self.summary
        if summary["errors"]:
            return 2
        if summary["failed"]:
            return 1
        return 0


@dataclass
class RulesConfig:
    settings: Settings
    checks: list[CheckDef]
