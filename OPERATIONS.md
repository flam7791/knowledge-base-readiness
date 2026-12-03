# Operating model (sample)

Designed for production; operated as a prototype. Thresholds are illustrative and would be agreed with the service owner before a pilot.

## 1. Release gate (before the first note reaches a service owner)
- [ ] Rules and their thresholds agreed with the knowledge manager; glossary filled with the organisation's acronyms
- [ ] Matching audited: 50 random lines of `matches.csv` checked by a service-desk analyst, at least 80% judged right
- [ ] Business-case assumptions agreed with finance and recorded in `config/business_case.json`
- [ ] Unit tests and the CI workflow green; every must-pass note case passes on the target model (not only simulated)
- [ ] Owner and backup named; previous tag kept for rollback

## 2. Rollout
Run on one service desk's knowledge base for three months, re-running monthly as articles are fixed. Success metric fixed before launch: ready-article coverage of tickets up by at least 15 points and every blocker removed within the first month. Widen to other desks if both hold; stop and review the rules if the knowledge manager rejects more than a fifth of the findings.

## 3. Monitoring
| Signal | Source | Frequency | Alert |
|---|---|---|---|
| Content readiness | facts.json: ready / fix / not usable | monthly | any new blocker |
| Demand coverage | facts.json: coverage_pct | monthly | ready coverage falls |
| Matching quality | sampled `matches.csv` review | quarterly | below 80% judged right |
| Note grounding | `check_note.py` on every draft | every draft | any failure |
| Cost | model tokens per note (provider usage page) | monthly | above 2x the pilot median |

Format: `ops/sample-monitoring-log.csv` (invented data).

## 4. Feedback into evals
Every confirmed failure (a number not in facts.json, a quoted ticket, an estimate presented as a saving) becomes a must-pass case in `evals/EVALS.md` before the fix ships; every disputed rule finding becomes a unit test.

## 5. Change and drift
Re-run the regression set on any change to the skill, the rules, the business-case model or the model version. Roll back to the previous tag if a must-pass case regresses and the fix is not same-day.

## 6. Incident runbook
| Incident | Detected by | Contain | Follow-up |
|---|---|---|---|
| A secret or a person's details in a note or an agent answer | check_note, review, user report | withdraw the note; unpublish the article; rotate the secret | new privacy case; tighten R09 |
| Savings figure relied on as measured | review, finance query | re-issue the note with the estimate label | new eval case |
| Injected text obeyed | reviewer | stop drafting; revert to previous tag | new injection case |
| Cost spike | monthly cost check | smaller model or manual note | cap per run |

## 7. Ownership and retirement
Owner: the knowledge manager of the service desk. Backup: the service-desk team lead. Review every three months. Retire when the knowledge platform measures the same rules natively.
