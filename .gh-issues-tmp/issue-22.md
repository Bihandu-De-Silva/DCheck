## Goal
Wire the engine and the report renderers to the `dcheck run` command with the exact options, messages, and exit codes.

## Spec
Sections 13.2, 16, 9.4, 18.7, 15.

## Tasks
- [ ] `dcheck run` options exactly as in the Section 13.2 table: `--db PATH` (required), `--rules PATH` (required), `--format text|json` (default `text`), `--samples N` (`IntRange(0, 20)`), `--timeout S` (`IntRange(1, 600)`), `--output PATH`, `--no-color`, `--quiet`. Every option has the one-line help text from the table.
- [ ] Strict order: (1) load rules -> problems printed per Section 9.4, exit 2; (2) open database -> `ERROR: {message}` to stderr, exit 2; (3) `run_checks(...)`, close the database in `finally`; (4) render; (5) deliver and exit with `report.exit_code`.
- [ ] Rules problems on stderr: `ERROR: invalid rules file: {path}` then one `  - {msg}` line per message; `RulesFileError`: `ERROR: {message}`. Nothing on stdout; exit 2.
- [ ] Color decision (stdout text only): put the rule in a small pure helper `use_color(no_color: bool, env, isatty: bool) -> bool` that returns `(not no_color) and ("NO_COLOR" not in env) and isatty`; the command calls it with `os.environ` and `sys.stdout.isatty()`. `--output` files and JSON always render with `color=False`.
- [ ] Delivery: no `--output` -> report to stdout with `click.echo(rendered, nl=False, color=use_color)`; with `--output` -> write UTF-8 with `newline="\n"`, print `Report written to {path}` to stdout; write failure -> stderr `ERROR: cannot write report to {path}: {reason}`, exit 2.
- [ ] `KeyboardInterrupt` anywhere -> stderr `Interrupted.`, exit 130.
- [ ] Tests in `tests/test_cli.py`: `--help` lists all 8 options; all-pass rules -> exit 0 with summary `Summary: {N} passed, 0 failed, 0 warnings, 0 errors in `; warning-only failure -> exit 0 and text contains `1 warning`; missing DB -> stderr `ERROR: database file not found: ` exit 2; missing rules -> `ERROR: rules file not found: ` exit 2; invalid rules -> `  - ` list on stderr, stdout empty, exit 2; `--format xml` -> usage error exit 2; `--samples 0` -> no `samples:` line in text; `--quiet` -> no PASS lines, summary present, exit unchanged; `--quiet --format json` -> full JSON; `--output report.json --format json` -> stdout `Report written to {path}`, file parses, no ANSI codes; `--output` to a missing folder -> `ERROR: cannot write report to ` exit 2; `--no-color` and `NO_COLOR=1` -> no `\x1b` in stdout; unit tests for `use_color` cover the combinations of `no_color`, `NO_COLOR` in env, and `isatty`; `render_text(report, color=True)` contains `\x1b[` and `color=False` does not; `dcheck --version` prints `dcheck 0.1.0` exit 0; `dcheck` with no arguments prints help on stdout exit 0; `--db` and `--rules` paths with spaces work; a rules file naming a missing table -> `ERROR` row in the report, other checks shown, exit 2.

## Done when
- All listed tests pass.