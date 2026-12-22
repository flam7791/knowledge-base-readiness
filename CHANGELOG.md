# Changelog

## v0.1.1 - 2026-12-22

No behaviour change.

- System card: intended use, what is out of scope, how it can fail, evaluation and human oversight.
- `aief check --strict` in CI, so the repository is held to the portfolio's engineering standards.

## v0.1.0 - 2026-12-03
- First public version: `kbready` (eleven readiness rules with blockers, near-duplicate detection, Markdown and CSV article loading including front-matter cards, ticket-to-article matching with TF-IDF within category, coverage per category, gaps, fix-first list, three-scope business case under low/base/high assumptions, facts.json, readiness.md and matches.csv, seeded synthetic service desk).
- `readiness-brief` Claude skill v0.1.0: drafts the service owner's decision note from facts.json, DRAFT only.
- 21 unit tests, 13 note eval cases, 19 adversarial notes from the independent review, CI workflow.
