"""Tests for report helpers, the text renderer, and JSON output."""

import json
import re

from conftest import build_report
from dcheck.models import CheckResult
from dcheck.report import (
    ascii_safe,
    clean_message,
    clean_text,
    render_json,
    render_text,
    sanitize_samples,
)

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def result(**overrides):
    fields = dict(
        name="chk",
        type="not_null",
        severity="error",
        description="",
        table="t",
        status="pass",
        failures=0,
        message="ok",
        samples=[],
        error_kind=None,
        duration_ms=1,
    )
    fields.update(overrides)
    return CheckResult(**fields)


PASS_RESULT = result(
    name="orders_id_not_null", message="no NULL values in orders.id"
)
FAIL_RESULT = result(
    name="orders_status_accepted",
    type="accepted_values",
    description="Status must use the known values.",
    status="fail",
    failures=1,
    message="1 row not in the accepted list",
    samples=[{"status": "pendig"}],
    duration_ms=2,
)
ERROR_RESULT = result(
    name="orders_slow",
    type="custom_sql",
    table=None,
    status="error",
    failures=None,
    message="check timed out after 1s",
    error_kind="timeout",
    duration_ms=1003,
)


def sample_report():
    return build_report(
        [PASS_RESULT, FAIL_RESULT, ERROR_RESULT], duration_ms=40
    )


def test_render_text_full_report():
    text = render_text(sample_report())
    expected = (
        "dcheck 0.1.0 | database: shop.db | rules: dcheck.toml\n"
        "\n"
        "Status  Check                   Severity  Message\n"
        "PASS    orders_id_not_null      error     no NULL values in orders.id\n"
        "FAIL    orders_status_accepted  error     1 row not in the accepted list\n"
        "    samples:\n"
        '      status = "pendig"\n'
        "ERROR   orders_slow             error     check timed out after 1s\n"
        "\n"
        "Summary: 1 passed, 1 failed, 0 warnings, 1 errors in 0.04 s\n"
    )
    assert text == expected
    assert text.isascii()


def test_render_text_quiet_with_rows():
    text = render_text(sample_report(), quiet=True)
    expected = (
        "Status  Check                   Severity  Message\n"
        "FAIL    orders_status_accepted  error     1 row not in the accepted list\n"
        "    samples:\n"
        '      status = "pendig"\n'
        "ERROR   orders_slow             error     check timed out after 1s\n"
        "\n"
        "Summary: 1 passed, 1 failed, 0 warnings, 1 errors in 0.04 s\n"
    )
    assert text == expected
    assert text.isascii()


def test_render_text_quiet_nothing_to_show():
    report = build_report([PASS_RESULT], duration_ms=40)
    text = render_text(report, quiet=True)
    assert text == (
        "Summary: 1 passed, 0 failed, 0 warnings, 0 errors in 0.04 s\n"
    )
    assert text.isascii()


def test_render_text_summary_wording():
    one = result(
        name="w1",
        severity="warning",
        status="fail",
        failures=1,
        message="warn",
    )
    two = result(
        name="w2",
        severity="warning",
        status="fail",
        failures=1,
        message="warn",
    )
    text_one = render_text(build_report([one], duration_ms=0))
    assert text_one.endswith(
        "Summary: 0 passed, 0 failed, 1 warning, 0 errors in 0.00 s\n"
    )
    assert text_one.isascii()
    text_two = render_text(build_report([one, two], duration_ms=0))
    assert text_two.endswith(
        "Summary: 0 passed, 0 failed, 2 warnings, 0 errors in 0.00 s\n"
    )
    assert text_two.isascii()


def test_render_text_sample_value_formatting():
    row = result(
        name="fmt",
        status="fail",
        failures=1,
        message="bad",
        samples=[
            {
                "name": "Jos\u00e9",
                "missing": None,
                "count": 3,
                "ratio": 1.5,
                "ok": True,
            }
        ],
    )
    text = render_text(build_report([row]), quiet=True)
    assert (
        '      name = "Jos\\u00e9", missing = NULL, count = 3, '
        "ratio = 1.5, ok = True"
    ) in text
    assert text.isascii()


def test_render_text_ascii_safe_header_and_message():
    row = result(name="m", message="caf\u00e9")
    report = build_report(
        [row],
        database="Jos\u00e9/shop.db",
        rules_file="r\u00e8gles.toml",
    )
    text = render_text(report)
    assert r"database: Jos\u00E9/shop.db | rules: r\u00E8gles.toml" in text
    assert r"caf\u00E9" in text
    assert text.isascii()


def test_render_text_control_chars_escaped():
    row = result(
        name="ctl",
        status="fail",
        failures=1,
        message="bad\x1b[31m",
        samples=sanitize_samples([{"s": "x\x07y"}], 60),
    )
    text = render_text(build_report([row]))
    assert r"bad\x1B[31m" in text
    assert r'      s = "x\\x07y"' in text
    assert "\x1b" not in text
    assert "\x07" not in text
    assert text.isascii()


def test_render_text_color_optional():
    warning = result(
        name="w",
        severity="warning",
        status="fail",
        failures=1,
        message="warn",
    )
    report = build_report(
        [PASS_RESULT, FAIL_RESULT, warning, ERROR_RESULT], duration_ms=40
    )
    plain = render_text(report, color=False)
    colored = render_text(report, color=True)
    assert "\x1b" not in plain
    assert "\x1b[32mPASS" in colored
    assert "\x1b[31mFAIL" in colored
    assert "\x1b[33mFAIL" in colored
    assert "\x1b[31mERROR" in colored
    assert ANSI_RE.sub("", colored) == plain
    assert colored.isascii()


def test_clean_text():
    assert clean_text("a\x1b[31mb\x07") == "a\\x1B[31mb\\x07"
    assert clean_text("\x7f") == "\\x7F"
    assert clean_text("\x85") == "\\x85"
    assert clean_text("Jos\u00e9") == "Jos\u00e9"
    assert clean_text("plain") == "plain"


def test_ascii_safe():
    assert ascii_safe("Jos\u00e9") == "Jos\\u00E9"
    assert ascii_safe("\U0001F600") == "\\U0001F600"
    assert ascii_safe("\x1b") == "\\x1B"
    assert ascii_safe("abc") == "abc"


def test_clean_message_collapses_newlines_and_caps():
    assert clean_message("a\n\nb\t c") == "a b c"
    assert clean_message("  x  ") == "x"
    assert clean_message("bad\x1bmsg") == "bad\\x1Bmsg"
    capped = clean_message("a" * 600)
    assert len(capped) == 500
    assert capped == "a" * 497 + "..."


def test_sanitize_samples_values_and_truncation():
    hundred = "a" * 100
    original = [{"v": hundred}]
    out60 = sanitize_samples(original, 60)
    assert out60[0]["v"] == "a" * 57 + "..."
    assert len(out60[0]["v"]) == 60
    assert original[0]["v"] == hundred
    out10 = sanitize_samples([{"v": hundred}], 10)
    assert out10[0]["v"] == "a" * 7 + "..."
    assert len(out10[0]["v"]) == 10
    assert sanitize_samples([{"v": "short"}], 60) == [{"v": "short"}]


def test_sanitize_samples_types():
    samples = [
        {
            "none": None,
            "flag": True,
            "count": 7,
            "ratio": 1.5,
            "inf": float("inf"),
            "neg_inf": float("-inf"),
            "nan": float("nan"),
            "blob": b"abc",
            "text": "a\x1b[31mb\x07",
        }
    ]
    out = sanitize_samples(samples, 60)
    assert out == [
        {
            "none": None,
            "flag": True,
            "count": 7,
            "ratio": 1.5,
            "inf": "Infinity",
            "neg_inf": "-Infinity",
            "nan": "NaN",
            "blob": "<blob 3 bytes>",
            "text": "a\\x1B[31mb\\x07",
        }
    ]
    assert out[0]["text"] == "a\\x1B[31mb\\x07"


def test_render_text_non_finite_float_rendered_as_string():
    row = result(
        name="inf",
        status="fail",
        failures=1,
        message="bad",
        samples=sanitize_samples([{"v": float("inf")}], 60),
    )
    text = render_text(build_report([row]))
    assert '      v = "Infinity"' in text
    assert text.isascii()


def test_render_text_unknown_sample_value_uses_str_and_escapes():
    row = result(
        name="obj",
        status="fail",
        failures=1,
        message="bad",
        samples=sanitize_samples([{"v": 12}, {"v": "\u00e9"}], 60),
    )
    text = render_text(build_report([row]))
    assert '"\\u00e9"' in text
    assert text.isascii()


def test_render_text_trailing_newline_single():
    text = render_text(sample_report())
    assert text.endswith("\n")
    assert not text.endswith("\n\n")
    text_quiet = render_text(
        build_report([PASS_RESULT], duration_ms=40), quiet=True
    )
    assert text_quiet.endswith("\n")
    assert not text_quiet.endswith("\n\n")


def _reject_constant(value):
    raise AssertionError(f"non-strict JSON constant: {value}")


def test_render_json_key_order_and_values():
    report = sample_report()
    text = render_json(report)
    assert text.endswith("\n")
    assert not text.endswith("\n\n")
    assert text.isascii()
    obj = json.loads(text, parse_constant=_reject_constant)
    assert list(obj.keys()) == [
        "schema_version",
        "tool",
        "run",
        "summary",
        "checks",
    ]
    assert obj["schema_version"] == 1
    assert list(obj["tool"].keys()) == ["name", "version"]
    assert obj["tool"] == {"name": "dcheck", "version": "0.1.0"}
    assert list(obj["run"].keys()) == [
        "database",
        "rules_file",
        "started_at",
        "duration_ms",
    ]
    assert obj["run"] == {
        "database": "shop.db",
        "rules_file": "dcheck.toml",
        "started_at": "2026-12-27T09:00:00Z",
        "duration_ms": 40,
    }
    assert list(obj["summary"].keys()) == [
        "total",
        "passed",
        "failed",
        "warnings",
        "errors",
    ]
    assert obj["summary"] == {
        "total": 3,
        "passed": 1,
        "failed": 1,
        "warnings": 0,
        "errors": 1,
    }
    assert [list(check.keys()) for check in obj["checks"]] == [
        [
            "name",
            "type",
            "severity",
            "description",
            "table",
            "status",
            "failures",
            "message",
            "samples",
            "error_kind",
            "duration_ms",
        ]
    ] * 3
    assert obj["checks"][0] == {
        "name": "orders_id_not_null",
        "type": "not_null",
        "severity": "error",
        "description": "",
        "table": "t",
        "status": "pass",
        "failures": 0,
        "message": "no NULL values in orders.id",
        "samples": [],
        "error_kind": None,
        "duration_ms": 1,
    }
    assert obj["checks"][1]["samples"] == [{"status": "pendig"}]
    assert obj["checks"][1]["error_kind"] is None
    assert obj["checks"][2]["table"] is None
    assert obj["checks"][2]["failures"] is None
    assert obj["checks"][2]["error_kind"] == "timeout"


def test_render_json_ascii_and_sample_rows():
    row = result(
        name="fmt",
        status="fail",
        failures=1,
        message="bad",
        samples=sanitize_samples(
            [
                {
                    "b": "Jos\u00e9",
                    "a": None,
                    "inf": float("inf"),
                    "nan": float("nan"),
                    "n": 3,
                }
            ],
            60,
        ),
    )
    text = render_json(build_report([row]))
    obj = json.loads(text, parse_constant=_reject_constant)
    samples = obj["checks"][0]["samples"]
    assert samples == [
        {
            "b": "Jos\u00e9",
            "a": None,
            "inf": "Infinity",
            "nan": "NaN",
            "n": 3,
        }
    ]
    assert list(samples[0].keys()) == ["b", "a", "inf", "nan", "n"]
    assert '"Infinity"' in text
    assert '"NaN"' in text
    assert "\\u00e9" in text
    assert text.isascii()


def test_render_json_description_is_always_string():
    row = result(name="d", description="", message="ok")
    obj = json.loads(render_json(build_report([row])))
    assert obj["checks"][0]["description"] == ""
    assert obj["checks"][0]["samples"] == []
    assert obj["checks"][0]["error_kind"] is None
    assert obj["checks"][0]["table"] == "t"
