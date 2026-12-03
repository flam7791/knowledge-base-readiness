# Design decisions

| # | Decision | Alternatives considered | Why |
|---|---|---|---|
| D1 | Score content before anything else | Start with a pilot agent and learn from wrong answers | Wrong answers spend trust that a later fix cannot buy back; a content check costs an afternoon |
| D2 | Blockers (unpublished, personal data, secrets) override the score | A weighted score only | An article with a password in it is not "90% ready"; the agent will quote it to anyone |
| D3 | Findings name the kind of value, never the value | Show the offending line | The report circulates further than the knowledge base |
| D4 | Tickets as the measure of demand | Page views; a survey | Tickets carry the question and the handling time, which is what a knowledge agent can save |
| D5 | TF-IDF within a category, linked articles first, every match in matches.csv | Embeddings; a language model classifier | Explainable, no dependency, no data leaving the machine; the audit file makes its limit (a generic article absorbing specific questions) visible |
| D6 | Ticket text never leaves the matcher | Quote examples in the report | Ticket descriptions carry names and personal circumstances; numbers and terms are enough to find the tickets |
| D7 | Three scopes x three deflection rates, assumptions in one file | One savings figure | The decision is about sequencing (fix, then build), and the range is the honest answer |
| D8 | The note agent drafts; the owner decides | Automatic go/no-go | A business case commits budget and people; a person signs it |
