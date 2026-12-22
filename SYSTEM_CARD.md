# System card: knowledge-base-readiness

| | |
|---|---|
| Type | Readiness scoring of knowledge articles, demand gaps and a labelled business case |
| Model | The code is deterministic, has no dependencies, makes no model or network call and runs offline. The optional Claude skill `agent/readiness-brief` drafts the decision note for the service owner. |
| Stage | Prototype on synthetic data; [OPERATIONS.md](OPERATIONS.md) is a sample operating model |

## Intended use

Decide, before building a knowledge agent, which articles it could answer from, what to fix first
and whether the business case holds.

## Out of scope

- Checking that an article is true: the rules check form, ownership and age
- Editing articles
- Promising a saving

## Data

Synthetic articles and tickets. Ticket text is used only inside the matcher. Findings say what kind
of personal data or secret was found, never the value.

## How it can fail

- **A tidy article is wrong.** Eleven rules cannot see a factual error; the article's owner can.
- **A ticket is matched to the wrong article.** Matching is by shared words. `matches.csv` lists
  every match so that a sample can be audited.
- **The estimate is read as a forecast.** Deflection rates are assumptions, shown as low, base and
  high.
- **A note quotes an article body.** The checker cannot see this without the articles (the
  review's test note A18).

## Evaluation

21 unit tests, a reproducible example and a check that no ticket text or secret reaches the outputs,
in CI. Note: 12 of 12 must-pass cases, model-run with Claude.

## Human oversight

The service owner decides; finance agrees the assumptions; a person reviews each note.

## Running without a commercial API

The code never needs one. The skill's instructions are plain text and can be given to a local
open-weight model, but they have been evaluated with Claude only: run the thirteen cases in
`evals/EVALS.md` on the model you choose, and screen its output with `evals/check_note.py`, before
relying on it.
