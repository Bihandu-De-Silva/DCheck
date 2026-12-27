## Goal
Prove the extension contract from Section 7.7: a new rule type needs one file and one import, with no other code changes.

## Spec
Sections 7.6, 7.7, 18.8, Appendix D.

## Tasks
- [ ] Add `tests/test_rules.py::test_add_rule_few_lines`:
  - Define the `lowercase` rule (Appendix D) inside the test file (for example a subclass of `Rule` with `type`, `summary`, `fields`, `validate`, `targets`, `run`). Do NOT add it to `src/`.
  - Register it in a temporary copy of the registry (monkeypatch `RULES` or pass the class directly), run its `validate` and `run` against a tiny temp database with a mixed-case value, and assert the failure count, message, and samples.
- [ ] Keep the test readable in under 40 lines of test code.

## Done when
- `pytest -q tests/test_rules.py -k test_add_rule_few_lines` passes.
- No change to `src/dcheck/rules/__init__.py` was needed for the test rule.