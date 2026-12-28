"""Report sanitizing and rendering (spec Section 12)."""

import json
import math
import re
from typing import Any

import click

from . import __version__
from .models import CheckResult, RunReport

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_WHITESPACE_RE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Escape control characters as \\xNN (uppercase hex)."""
    if _CONTROL_RE.search(text) is None:
        return text
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if cp < 32 or 127 <= cp <= 159:
            out.append(f"\\x{cp:02X}")
        else:
            out.append(ch)
    return "".join(out)


def ascii_safe(text: str) -> str:
    """Apply clean_text, then escape every code point above 126."""
    cleaned = clean_text(text)
    if cleaned.isascii():
        return cleaned
    out: list[str] = []
    for ch in cleaned:
        cp = ord(ch)
        if cp <= 126:
            out.append(ch)
        elif cp <= 0xFFFF:
            out.append(f"\\u{cp:04X}")
        else:
            out.append(f"\\U{cp:08X}")
    return "".join(out)


def _truncate(text: str, limit: int) -> str:
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text


def clean_message(text: str) -> str:
    """Collapse whitespace, escape control chars, cap at 500 characters."""
    collapsed = _WHITESPACE_RE.sub(" ", text).strip()
    return _truncate(clean_text(collapsed), 500)


def _sanitize_value(value: Any, max_value_length: int) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        return value
    if isinstance(value, str):
        return _truncate(clean_text(value), max_value_length)
    if isinstance(value, bytes):
        return f"<blob {len(value)} bytes>"
    return _truncate(clean_text(str(value)), max_value_length)


def sanitize_samples(
    samples: list[dict[str, Any]], max_value_length: int
) -> list[dict[str, Any]]:
    """Return new sample dicts with cleaned and truncated values."""
    return [
        {key: _sanitize_value(value, max_value_length) for key, value in sample.items()}
        for sample in samples
    ]


def _token(result: CheckResult) -> str:
    if result.status == "pass":
        return "PASS"
    if result.status == "fail":
        return "FAIL"
    return "ERROR"


def _color_for(token: str, severity: str) -> str:
    if token == "PASS":
        return "green"
    if token == "FAIL":
        return "yellow" if severity == "warning" else "red"
    return "red"


def _sample_value_text(value: Any) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if value is None:
        return "NULL"
    return str(value)


def render_text(
    report: RunReport, *, color: bool = False, quiet: bool = False
) -> str:
    """Render the run report as ASCII text (spec Section 12.2)."""
    shown = [
        result
        for result in report.results
        if not quiet or result.status != "pass"
    ]
    lines: list[str] = []

    if not quiet:
        lines.append(
            f"dcheck {__version__} | database: {ascii_safe(report.database)} "
            f"| rules: {ascii_safe(report.rules_file)}"
        )
        lines.append("")

    w1 = max([len("Status")] + [len(_token(r)) for r in shown])
    w2 = max([len("Check")] + [len(r.name) for r in shown])
    w3 = max([len("Severity")] + [len(r.severity) for r in shown])

    table_printed = False
    if not quiet or shown:
        lines.append(
            f"{'Status'.ljust(w1)}  {'Check'.ljust(w2)}  "
            f"{'Severity'.ljust(w3)}  Message".rstrip()
        )
        table_printed = True

    for result in shown:
        token = _token(result)
        if color:
            token_cell = click.style(
                token, fg=_color_for(token, result.severity)
            ) + " " * (w1 - len(token))
        else:
            token_cell = token.ljust(w1)
        name_cell = result.name.ljust(w2)
        severity_cell = result.severity.ljust(w3)
        message = ascii_safe(result.message)
        lines.append(
            (f"{token_cell}  {name_cell}  {severity_cell}  {message}").rstrip()
        )
        table_printed = True
        if result.status in ("fail", "error") and result.samples:
            lines.append("    samples:")
            for sample in result.samples:
                pairs = ", ".join(
                    f"{ascii_safe(key)} = "
                    f"{ascii_safe(_sample_value_text(value))}"
                    for key, value in sample.items()
                )
                lines.append(("      " + pairs).rstrip())

    if table_printed:
        lines.append("")

    summary = report.summary
    warnings = summary["warnings"]
    warning_word = "warning" if warnings == 1 else "warnings"
    seconds = f"{report.duration_ms / 1000:.2f}"
    lines.append(
        f"Summary: {summary['passed']} passed, {summary['failed']} failed, "
        f"{warnings} {warning_word}, {summary['errors']} errors "
        f"in {seconds} s"
    )
    return "\n".join(lines) + "\n"


def render_json(report: RunReport) -> str:
    """Render the run report as strict, deterministic JSON (Section 12.3)."""
    payload = {
        "schema_version": 1,
        "tool": {"name": "dcheck", "version": __version__},
        "run": {
            "database": report.database,
            "rules_file": report.rules_file,
            "started_at": report.started_at,
            "duration_ms": report.duration_ms,
        },
        "summary": report.summary,
        "checks": [
            {
                "name": result.name,
                "type": result.type,
                "severity": result.severity,
                "description": result.description,
                "table": result.table,
                "status": result.status,
                "failures": result.failures,
                "message": result.message,
                "samples": result.samples,
                "error_kind": result.error_kind,
                "duration_ms": result.duration_ms,
            }
            for result in report.results
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
