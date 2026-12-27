## Goal
Create the installable Python package `dcheck` and a CLI entry point that answers `--version` and `--help`.

## Spec
Sections 4, 5, 6, 13.1, Appendix C, WP-0.

## Tasks
- [ ] Create `pyproject.toml` exactly as in Appendix C: name `dcheck`, version `0.1.0`, `requires-python = ">=3.11"`, runtime dependency `click>=8.1,<9`, dev dependency `pytest>=8,<9`, console script `dcheck = "dcheck.cli:main"`, setuptools `src` layout, pytest `testpaths = ["tests"]`.
- [ ] Create `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.egg-info/`, `dist/`, `build/`, `examples/shop.db`.
- [ ] Create `src/dcheck/__init__.py` with only `__version__ = "0.1.0"`.
- [ ] Create `src/dcheck/__main__.py` that calls `main()` from `.cli`.
- [ ] Create `src/dcheck/cli.py` with the click group `main`: root help lists the commands `run`, `validate`, `rules`, `init` with the one-line texts in Section 13.1, the epilog examples, and `--version` that prints `dcheck 0.1.0`. To show the four commands before their code exists, either register placeholder click commands (help text only) or build the command list in the help from a fixed table; #22 and #23 replace them with the real commands.
- [ ] Running `dcheck` with no subcommand prints the root help to stdout and exits 0. Use `@click.group(invoke_without_command=True)` and print help plus `ctx.exit(0)` in the callback, because the click default exits with 2.
- [ ] Create the empty `tests/` folder.

## Done when
- `python -m venv .venv`, activate, `pip install -e ".[dev]"` succeeds (Windows: `.venv\Scripts\activate`).
- `dcheck --version` prints `dcheck 0.1.0`, exit 0.
- `python -m dcheck --version` prints `dcheck 0.1.0`, exit 0.
- `dcheck` with no arguments prints help to stdout, exit 0.
- `pytest -q` runs.

## Out of scope
Do not implement the commands yet. They arrive in #22 and #23.