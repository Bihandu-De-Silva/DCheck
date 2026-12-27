## Goal
Add the three small commands that make the tool easy to learn and easy to check before a run.

## Spec
Sections 13.1, 13.3, 13.4, 13.5, 18.7.

## Tasks
- [ ] `dcheck validate --rules PATH` (required): success -> stdout `OK: {n} check` / `OK: {n} checks` (1 check is singular), exit 0. Problems -> same stderr format as #22, exit 2. No database access.
- [ ] `dcheck rules`: stdout, exit 0:
  - line `Built-in rule types (8):`, blank line, then 8 lines sorted by type name, each `  {type left-justified to 16}  {summary}`; summaries come from the `summary` attribute of each rule class and must be the exact strings in Section 13.4.
- [ ] `dcheck init [--path PATH] [--force]` (default path `dcheck.toml`): if the file exists without `--force` -> stderr `ERROR: {path} already exists (use --force to overwrite)`, exit 2. Write the template: Appendix A content with these three comment lines first: (1) `# dcheck rules file. schema_version must stay the first key.` (2) `# Rule reference: run ` followed by one backtick character, then `dcheck rules`, then one backtick character, then ` or see README.md.` (3) `# Validate without a database: dcheck validate --rules <this file>`. Success -> stdout `Created {path}`, exit 0. `OSError` -> stderr `ERROR: cannot write {path}: {reason}`, exit 2.
- [ ] Tests in `tests/test_cli.py`: `validate` valid (Appendix A content or the built-in template) -> `OK: 11 checks` exit 0; `validate` invalid -> exit 2; `OK: 1 check` for a one-check file; `rules` exact 8 lines in alphabetical order with the Section 13.4 summaries; `init` -> file created, `Created dcheck.toml`; second `init` -> exit 2 with message; `init --force` -> exit 0; the created file passes `validate` with `OK: 11 checks`; `init --path missing/dir/x.toml` -> `ERROR: cannot write ` exit 2.

## Done when
- All listed tests pass.