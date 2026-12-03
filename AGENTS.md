# AGENTS.md

Instructions for coding agents working in this repository.

## Commands

```bash
python -m unittest discover -s tests            # every rule below has a test
PYTHONPATH=src python -m kbready sample         # only when the sample generator changes
PYTHONPATH=src python -m kbready run --as-of 2026-11-30 --out reports/example --sample
python evals/make_cases.py                      # rebuild eval inputs after a facts.json format change
python evals/check_note.py <facts.json> <note.md> data/sample/tickets.csv
python tools/check_limits.py --platform claude-skill agent/readiness-brief
python tools/scrub_check.py .
```

## Invariants nobody may weaken

1. Ticket text stays inside `demand.py`. No output (facts.json, readiness.md, matches.csv) may contain a ticket description; terms are single words of letters only.
2. R09 findings name the kind of value found, never the value. An article with a blocker is `not usable` whatever its score.
3. Every business-case input that is not measured lives in `config/business_case.json`; the output is labelled ESTIMATE and always carries low, base and high.
4. Never change matching thresholds to make the example look better; a threshold change is justified by an audit of `matches.csv` and recorded in `docs/design-decisions.md`.
5. The note agent drafts; nothing in the repository sends, publishes or edits an article.
6. No runtime dependencies, no model calls in the pipeline. The language model only drafts the note.
7. A change to the rules, the facts.json format or the business case updates `reports/example`, the eval inputs and the CHANGELOG in the same commit, and re-runs the regression set in `evals/EVALS.md`.
