## Goal
Make database values safe to print, then render the human-readable text report.

## Spec
Sections 12.1, 12.2, 12.4, 14 (SEC-8), 18.6.

## Tasks
- [ ] `src/dcheck/report.py` helpers:
  - `clean_text(text)`: replace each character with code point below 32, or 127..159 inclusive, with the 4-character escape `\xNN` (uppercase hex, e.g. `\x1B`). Other characters stay unchanged.
  - `ascii_safe(text)`: apply `clean_text`, then replace code points above 126 with `\uXXXX` (up to 0xFFFF) or `\UXXXXXXXX`. Result is pure ASCII.
  - `clean_message(text)`: collapse every whitespace run to one space, strip, apply `clean_text`, cap at 500 characters with `...`.
  - `sanitize_samples(samples, max_value_length) -> list[dict]`: new dicts in the same order; per value: `None` -> `None`; `bool`/`int`/finite `float` -> unchanged; non-finite float -> string `"Infinity"`, `"-Infinity"`, `"NaN"`; `str` -> `clean_text` then truncate; `bytes` -> `"<blob N bytes>"`; anything else -> `clean_text(str(v))` then truncate. Truncate: if longer than `max_value_length`, return `s[:max_value_length - 3] + "..."`.
  - `render_text(report, *, color=False, quiet=False) -> str`: follow Section 12.2 line by line.
    - Output is ASCII only: apply `ascii_safe` to the two header paths, each message, each sample key, and each formatted sample value.
    - Colors only when `color=True`: use `click.style` on the status tokens (PASS green; FAIL red for `error`, yellow for `warning`; ERROR red). Never change the tokens.
    - Steps: header + blank line (omitted in quiet); header row `Status  Check  Severity  Message`; result rows (quiet: only non-pass); column widths `w1 = max(len("Status"), max token len)`, `w2 = max(len("Check"), max name len)`, `w3 = max(len("Severity"), max severity len)` over SHOWN rows; two spaces between cells; first three cells left-justified and padded; message last, not padded; each line right-stripped.
    - Sample block under fail/error rows that have samples: line `    samples:` then one line per sample: 6 spaces + `key = value` pairs joined by `, ` in dict order. Sample value text: str -> `json.dumps(value, ensure_ascii=True)`; `None` -> `NULL`; anything else `str(value)`.
    - Quiet with no rows to show: omit the table header row.
    - Print one blank line ONLY if a table line was printed. Then `Summary: {passed} passed, {failed} failed, {warnings} {warning_word}, {errors} errors in {seconds} s` with `warning` / `warnings` and `seconds = f"{report.duration_ms / 1000:.2f}"`. The summary is always printed and is the first line when nothing else was printed. Output ends with exactly one newline.
- [ ] Tests in `tests/test_report.py`: exact full-string comparisons for a small hand-built report (pass row, fail row with samples, error row); quiet mode (with rows and with nothing to show, no leading blank line); summary wording (`1 warning` vs `2 warnings`); string sample `"Jos\u00e9"` stays ASCII; `NULL`; truncation (100-char string at limit 60 -> 57 chars + `...`; limit 10 -> exactly 10); non-finite floats become `"Infinity"`; blob -> `"<blob 3 bytes>"`; control characters become `\x1B`; `clean_message` collapses newlines and caps at 500; `ascii_safe` escapes non-ASCII in a header path.

## Done when
- All tests in `tests/test_report.py` for the text renderer pass.
- `render_text(...).isascii()` is True for every test input.

## Notes
The engine (#20) calls `sanitize_samples` and `clean_message` from this module. Keep those helpers pure (no printing, no I/O).