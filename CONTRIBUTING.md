# Contributing

Useful contributions:

- Verify steps that worked against a real LLM application you own, with the command, query, or test.
- Corrections where a control is wrong, out of date, or caused a problem you have seen in production.
- Bypass cases for `llmguardref` helpers, submitted as a failing test plus a fix.
- Detection queries for the events in docs/09-logging-and-detection.md in other log platforms.

## Adding or changing a control

1. Add it to the YAML file for its domain in `controls/`. IDs run LLM-01 upward in file order with no gaps, so a new control in the middle means renumbering the ones after it and updating the docs. Renumbering is fine; the validator and the index builder catch anything you miss.
2. Fill every field: `id`, `title`, `severity` (critical, high, medium), `risk`, `requirement`, `verify` (at least one step a defender can run against their own system), `references` (https URLs or paths in this repo).
3. Mention the control ID in the guide named in the file's `guide` field. The validator checks this.
4. Run `python scripts/build_index.py` and commit the regenerated `docs/control-index.md` and README table.
5. Run the checks below.

## Changing the package

- Every behavior change needs a test. Guards and sanitizers need a test for the case they block and the case they allow.
- Keep dependencies to PyYAML. Helpers should be easy to read in one sitting.

## Style

- Short, direct sentences. Write for the engineer who has to fix it.
- No em dashes or en dashes. `scripts/check_dashes.py` enforces this.
- Use `example.com` hosts and obviously fake values. Never commit real keys or customer data.

## Out of scope

Jailbreak collections, prompt injection payload packs, attack tooling, or anything aimed at systems you do not own will not be merged. Test cases in this repo use harmless canaries against your own code.

## Checks

```bash
pip install -r requirements.txt
python scripts/validate_catalog.py
python scripts/build_index.py --check
python scripts/check_dashes.py
ruff check .
yamllint --strict -c .yamllint.yml .
python -m pytest -q
```
