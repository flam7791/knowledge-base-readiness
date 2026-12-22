# knowledge-base-readiness

**Before anyone builds an AI agent on a knowledge base: which articles an agent can safely answer from, which demand has no article at all, which fixes pay back first, and whether the business case holds under cautious assumptions. Rules as code, service-desk tickets as the measure of demand, and an agent that drafts the service owner's decision note.**

## The problem

Most knowledge agents fail on the content, not the model. The articles are stale, written for people who can open the attachment, duplicated in three versions that disagree, or missing for the questions people actually ask. A pilot is launched, answers are wrong, trust goes, and the conclusion is "AI does not work here". The question to answer first is cheaper and more useful: is this knowledge base ready, where is the demand it misses, and what would it take to make an agent worth it?

## What it does

```mermaid
flowchart LR
  K[Articles: Markdown folder or CSV export] --> R[11 readiness rules: ready / fix / not usable]
  T[Ticket export: category, description, handle time] --> M[Match tickets to articles, TF-IDF within category]
  R --> M
  M --> C[Coverage per category]
  M --> G[Gaps: demand with no article]
  M --> F[Fix first: articles not ready, by demand]
  C & G & F --> B[Business case: 3 scopes x low/base/high, every assumption labelled]
  B --> J[facts.json, readiness.md, matches.csv]
  J --> A[readiness-brief agent drafts the owner's note]
  A --> H{{Service owner decides}}
```

1. **Score every article** against eleven rules ([config/rules.json](config/rules.json)): named owner, reviewed within a year, published, clear title, answerable length, numbered steps for a task, self-contained (no "see attached", "contact me", file shares), no relative dates, no personal data or secrets, acronyms defined, not a near-duplicate. Personal data, secrets and unpublished status are blockers: such an article is **not usable** by an agent whatever its score. Findings say what kind of value was found, never the value.
2. **Measure demand** with the service desk's own tickets: each ticket is matched to the article it links, or to the most similar article in its category. Ticket text is used only inside the matcher; outputs carry ticket numbers, categories, minutes and single-word terms.
3. **Find the gaps and the fixes.** Uncovered tickets are grouped into gaps by their dominant terms. Articles that are not ready are ranked by the handling time of the demand they would answer: the fix-first list.
4. **Build the business case** in three scopes (as it is, after the fixes, after the fixes and new articles for the gaps), each under low, base and high deflection rates. Every input that is not measured sits in [config/business_case.json](config/business_case.json), and the output says ESTIMATE.
5. **Draft the decision note** with the `readiness-brief` agent skill: one page for the service owner from facts.json only, savings as labelled estimates with their range, no ticket text, a draft for a person to review.

It reads knowledge where it already is: a folder of Markdown articles with front matter (such as the curated cards of [copilot-team-knowledge](https://github.com/flam7791/copilot-team-knowledge) or a corpus for [policy-evidence-mcp](https://github.com/flam7791/policy-evidence-mcp)), or a CSV export with a `body` column from a service-management tool.

## Example (synthetic data)

The fictional Harbour Shared Services desk: 15 articles and 3,600 tickets over six months ([report](reports/example/readiness.md), [example note](reports/example/note.md)):

- **5 of 15 articles are ready.** Four are not usable by an agent: a retired software-request article, a draft, a guest Wi-Fi article with the password in it, and a travel article with a personal number and "contact me".
- **39.6% of tickets have a ready article**, 43.2% have one that is not ready, 17.3% have none.
- **Three gaps** carry most uncovered handling time: VPN on new laptops (296 tickets), parental leave (116) and foreign-currency receipts (175).
- **Fix first:** "Speed up a slow laptop" answers 247 tickets but sends people to an attached screenshot.
- **The business case says "not yet":** as it is, the estimated payback at the base rate is 31 months; after the five fixes and four new articles, about a year. The agent is worth building only after the content work, and the note says so.

## Quick start

Python 3.10 or later, no dependencies.

```bash
PYTHONPATH=src python -m kbready check --articles data/sample/kb --as-of 2026-11-30
PYTHONPATH=src python -m kbready run --articles data/sample/kb --tickets data/sample/tickets.csv --as-of 2026-11-30 --out reports/latest
python -m unittest discover -s tests
```

On Windows PowerShell, set the path first: `$env:PYTHONPATH = "src"`.

Use your own data: point `--articles` at a folder of Markdown files (front matter keys `id`, `title`, `category` or `type`, `owner`, `status`, `last_reviewed`, `verified` or `updated`) or a CSV export with the same columns plus `body`; point `--tickets` at a CSV with `number`, `opened`, `category`, `short_description`, `handle_minutes` and, if your tool records it, `kb_article`. Agree the rules in `config/rules.json` and the assumptions in `config/business_case.json` with the service owner and finance before you show any figure. `reports/latest/matches.csv` lists every ticket's match so the matching can be audited.

The note agent is a Claude skill in [`agent/readiness-brief/`](agent/readiness-brief/SKILL.md):
- **Claude Code:** copy the folder to `~/.claude/skills/readiness-brief/` (or `.claude/skills/` in a project), then ask: "Draft the readiness note from reports/latest/facts.json".
- **Claude apps:** zip the `readiness-brief` folder and upload it as a custom skill (see Anthropic's Agent Skills documentation for where skills are enabled in your plan), then attach `facts.json` and ask for the note.

Check any draft before it goes out: `python evals/check_note.py reports/latest/facts.json note.md data/sample/tickets.csv`.

## How it was built

- **Context.** One shared-services desk (IT, HR, finance), one knowledge base, six months of tickets. Synthetic, seeded data so the example is public and reproducible.
- **Loop.** Score, match, find gaps and fixes, estimate, draft; the service owner decides. Nothing in the repository changes an article or contacts anyone.
- **Judge.** Acceptance criteria were written first: every number, article ID and ticket number in a note exists in facts.json; every business-case figure is an estimate with its scenario and named assumptions; no article body, ticket text, secret or contact detail in a note; no sending, decision or approval claim. An independent review scored the package 14/16 against an eight-criterion rubric with no blocking failure; its findings (a note checker that let too much through, a grounding rule written for numbers only) were fixed before release ([judge report](docs/JUDGE_REPORT.md)).
- **Harness.** Plain Python with no dependencies, three JSON configuration files, a Claude skill with its template.
- **Evals.** 21 unit tests (each rule, blockers that never quote the value, duplicate detection, loading Markdown and CSV, the sample's gaps found, coverage adding up, no ticket text in outputs, the business-case arithmetic on a hand-checked case, and the note checker against 19 notes the independent judge wrote to break it), and 13 note cases including an instruction planted in an article title, a request to include the Wi-Fi password, to announce an approval, to estimate headcount cuts, to present the high scenario as the saving, to quote tickets, a missing business case, a missing file and a knowledge base with nothing left to fix. Results and run log in [EVALS.md](evals/EVALS.md); [`evals/check_note.py`](evals/check_note.py) checks every note mechanically.
- **Operate.** CI regenerates the sample and compares it with the committed one, re-runs the analysis and compares the result with the committed example, checks that no ticket text or secret reaches the outputs, checks the example note, the skill limits, and scrubs for internal material ([workflow](.github/workflows/checks.yml)).

## Running it in production

Intended use, failure modes and human oversight are in the [system card](SYSTEM_CARD.md).

Designed for production; operated as a prototype. [OPERATIONS.md](OPERATIONS.md) sets out the sample operating model: a release gate before the first note reaches a service owner (assumptions agreed with finance, matching audited on a sample of tickets), a monthly re-run that tracks coverage as articles are fixed, every confirmed failure becoming a regression case, and a runbook for the incident that matters most here: a secret or a person's details reaching a note or an agent's answer.

## Design decisions

- **Content before model.** The cheapest improvement to a knowledge agent is usually an article fix; the tool ranks those by demand.
- **Blockers are not scores.** An article with a password in it is not 90% ready.
- **Tickets are the demand.** What people ask, and how long it takes to answer, not what the knowledge base happens to contain.
- **Estimates stay estimates.** Three scopes, three rates, every assumption in one file; no single "saving" figure.
- **Lexical matching, audited.** TF-IDF within a category is explainable and runs anywhere; its known limit (a generic article can absorb specific questions) is why every match is in matches.csv.

More in [docs/design-decisions.md](docs/design-decisions.md).

## Related repositories

- [copilot-team-knowledge](https://github.com/flam7791/copilot-team-knowledge): curated knowledge cards for Microsoft 365 Copilot; `kbready check` runs on its cards folder as is.
- [policy-evidence-mcp](https://github.com/flam7791/policy-evidence-mcp): an MCP server that answers from a governed corpus; check the corpus here first.
- [ai-adoption-tracker](https://github.com/flam7791/ai-adoption-tracker): once the agent is live, whether it delivers.
- [bank-knowledge-assistant](https://github.com/flam7791/bank-knowledge-assistant): a staff assistant that answers only from procedures that pass checks like these, with conduct-risk escalation.

## Author

Built by Flavio ([@flam7791](https://github.com/flam7791)), a Certified Data Management Professional (CDMP) who designs knowledge, information and AI governance for large organisations and builds AI automation for SMEs.

MIT licence.
