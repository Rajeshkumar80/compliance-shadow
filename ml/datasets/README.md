# Datasets

All rows in `sample_clauses.csv` are **fictional** synthetic examples created for
schema development and evaluation plumbing. They are not official text and must
never be treated as legal evidence.

Columns follow the dataset schema in `docs/DATASETS.md` §5:

| Column | Meaning |
|---|---|
| document_id / version_id | Document + version the clause belongs to |
| page_number / clause_reference | Source location inside the document |
| text_span | Clause text (fictional) |
| rule_type | documentation / retention / taxation / procedural / licensing / governance |
| authority | Nominal authority (DGFT, CBIC) |
| publication_date / effective_date | Dates in ISO format |
| product_or_activity / conditions | Applicability context |
| reviewer_id | Fictional annotator id |

Real datasets will be collected via the DuckDuckGo discovery pipeline
(`backend/app/ingestion/`) with manual review, then versioned with DVC.
