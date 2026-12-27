## Goal
Write the user guide so a visitor can understand, install, and try the tool in a few minutes.

## Spec
Section 21. Also Section 15 for the tone (clear, direct, no hype).

## Tasks
- [ ] `README.md`, at most 200 lines, with these sections in this order: (1) title and one line: `dcheck — data-quality checks for SQLite databases. Read-only, rules in TOML.`; (2) What it does: 3 bullets; (3) Quick start: install, seed, validate, run, plus the Windows/POSIX activate note; (4) Example output: short text block based on Appendix B; (5) Rule types: table with type, one-line summary, and a 3–4 line TOML snippet each (show `in_range` with `max = "today"`); (6) Rules file notes: `schema_version` first, `[settings]` keys, `dcheck validate`; (7) CLI reference: 4 commands, `run` options, exit code table 0/1/2/130; (8) Security: 5 bullets (read-only open, authorizer blocks writes, timeouts, no network, rules are data not code) plus truncated samples and escaped control characters; (9) Limits: SQLite only, rules file is trusted, one table per check, dates compared as ISO text (timestamps -> `custom_sql` with `datetime('now')`), NULL handling summary from Section 10.9, speed depends on the database's indexes; (10) Add a new rule: the Appendix D code plus the 2 registration lines; (11) Development: venv, `pip install -e ".[dev]"`, `pytest -q`, seed, example run; (12) Decisions: any choices made under Section 1 item 6 (empty list is fine).
- [ ] Do NOT add badges, screenshots, a license file, a changelog, CI config, or a contributing guide.
- [ ] Every command and message shown in the README must match the real tool output. Run each command before you paste it.

## Done when
- Each section is present in order; the file is at most 200 lines.
- Copy-paste of the Quick start block works on a clean checkout, in the order shown.