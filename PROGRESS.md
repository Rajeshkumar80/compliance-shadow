# PROGRESS.md

## Task Status Table

| Task | Status | Depends | Notes |
|------|--------|---------|-------|
| T01: Repo skeleton | DONE | none | |
| T02: Backend scaffold | DONE | T01 | `pytest backend/tests/test_health.py` passes |
| T03: Frontend scaffold | DONE | T01 | `npm ci && npm test -- --run && npm run build` exits 0 |
| T04: Rule schema | DONE | T02 | `pytest backend/tests/test_rule_schema.py` 8 passed |
| T05: Persistence layer | DONE | T04 | `pytest backend/tests/test_store.py` 22 passed (mongomock + SQLite) |
| T06: Vector layer | DONE | T04 | `pytest backend/tests/test_vector.py` 7 passed, 1 skipped (Chroma path; Pinecone skipped) |
| T07: LLM client and tracing | DONE | T02 | `pytest backend/tests/test_llm.py` 7 passed |
| T08: Document extraction | DONE | T02 | `pytest backend/tests/test_extract.py` 8 passed |
| T09: Source fetcher with cache | DONE | T05 | `python scripts/fetch_sources.py --dry-run` → 45 URLs; live fetch: 11 succeeded (DGFT, RBI, CERT-In), 34 failed (SSL/403/404) |
| T10: Discovery via DuckDuckGo JSON | DONE | T09 | `python scripts/discover.py --dry-run` → 18 queries; live run: 0 results (DDG instant answer API limitation for site: queries) |
| T11: Rule extraction pipeline | DONE | T04, T07, T09 | `python scripts/extract_rules.py --selftest --mode deterministic` 1 valid rule; full run 114 rules (RBI 111, CERT-In 3). Ollama unreachable -> deterministic fallback logged in `_report.json` / SHORTFALL. | 
| T12: Rule target check | DONE | T11 | `python scripts/check_rule_counts.py` exits 1 with 114/300 and real reason in `rules/regulations/SHORTFALL.md` (no padding). |
| T13: Rule loader and filters | DONE | T05, T06, T12 | `pytest backend/tests/test_rules_loader.py` 5 passed |
| T14: Rules API | DONE | T13 | `pytest backend/tests/test_rules_api.py` 5 passed |
| T15: Business profile model | DONE | T04 | `pytest tests/test_business_profile.py` 5 passed | 
| T16: Applicability filter | DONE | T13, T15 | Same suite: `/api/v1/business-profile/applicable-rules` filters by size/sector/flags over 114 loaded rules |
| T17: Document upload and analysis endpoint | DONE | T08, T16 | `pytest tests/test_document_analysis_api.py` 5 passed (TXT/PDF/DOCX upload -> persisted findings) |
| T18: Clause analyst agent (LangGraph) | DONE | T06, T07, T16, T17 | `pytest tests/test_clause_analyst.py` 4 passed; unrelated cafeteria clause not flagged after precision threshold |
| T19: Deterministic threshold checker | DONE | T04 | `pytest tests/test_threshold_checker.py` 21 passed (all operators, boundaries, missing/non-numeric fields) |
| T20: Remediation generator | DONE | T18 | `pytest tests/test_remediation.py` 4 passed (gateway cannot bypass human approval; no patch/PR side effects) |
| T21: Review workflow | DONE | T17 | `pytest tests/test_review_workflow.py` 5 passed (approve/reject/amend status + ReviewDecision audit, 404/422 paths) |
| T22: Code rule set | DONE | T01 | `rules/code/mapping.json` covers all 11 check IDs; `pytest tests/test_code_rule_set.py` 4 passed |
| T23: Repo clone and scan | DONE | T22 | `pytest tests/test_local_scan.py` 2 passed (read-only local checkout; seeded remote inventory offline) |
| T24: Scanner runner | DONE | T22, T23 | `pytest tests/test_scan_api.py` 2 passed (scan job + analysis endpoint with seeded offline inventory) |
| T25: Code analyst agent | DONE | T18, T24 | `pytest tests/test_code_analyst.py` 2 passed (prioritised, evidence-backed, human-review-flagged) |
| T26: Scan API | DONE | T25 | `pytest tests/test_scan_api.py` (shared with T24); `/repo-scans/{job_id}/analysis` returns code-analyst view |
| T27: Cross-check (policy vs code) | DONE | T18, T25 | `pytest tests/test_cross_check.py` 3 passed (code_without_policy / covered_by_policy / policy_without_code rows; all require human review) |
| T28: Frontend screens | DONE | T14, T17, T21, T26 | `npm test` (3 passed) + `npm run build` (exits 0); bright palette, sidebar (Rules/Analyse/Scan/Review), 3-step upload wizard, severity badge with text label, fixed footer disclaimer |
| T29: Gold evaluation set and metrics | DONE | T18, T25 | `python scripts/evaluate_gold.py` -> precision=1.0 recall=1.0 f1=1.0 top1=1.0 (6 cases, 114 rules); `pytest scripts/tests/test_evaluate_gold.py` 1 passed |
| T30: End-to-end demo script and docs | DONE | T28, T29 | `python scripts/demo.py --scan` runs offline with temp SQLite; persists profile, document findings, approves one finding, runs repo scan; writes `docs/overnight/DEMO_RESULTS.json`; `pytest scripts/tests/test_demo.py` 1 passed |

---

## T01: Repo skeleton - Plan

1. Create directory layout per 00_MASTER_PROMPT
2. Add .gitignore with venv, node_modules, .env, __pycache__, rules/sources_cache/*.tmp, data/*.db
3. Create README.md stub
4. Create PROGRESS.md with task table (this file)
5. Verify branch is overnight/build

## Acceptance log

- T11: `python scripts/extract_rules.py --selftest --mode deterministic` -> `RBI: 1 rules`; full run -> `CERT-In: 3`, `RBI: 111`, report `extraction_mode: deterministic`. Ollama connection refused, so the documented deterministic fallback was used; no rules were padded.
- T12: `python scripts/check_rule_counts.py` -> `Total valid rules: 114`, exit 1; `SHORTFALL.md` records 186 short and why (LLM down, 34/45 official sources failed to fetch, DGFT JS shell).
- T15/T16: `cd backend; python -m pytest tests/test_business_profile.py -q` -> `.....` 5 passed.
- T17: `python -m pytest tests/test_document_analysis_api.py -q` -> `.....` 5 passed.
- T18: `cd backend; python -m pytest tests/test_clause_analyst.py -q -p no:warnings` -> `....` 4 passed (unrelated clause not flagged; evidence + human review on every finding).
- T19: `cd backend; python -m pytest tests/test_threshold_checker.py -q -p no:warnings` -> `.....................` 21 passed (>=, <=, >, <, ==, != boundaries; missing/non-numeric fields fail closed).
- T20: `cd backend; python -m pytest tests/test_remediation.py -q -p no:warnings` -> `....` 4 passed (LLM output forced back to `requires_human_approval=True`; no commit/PR/patch action).
- T21: `cd backend; python -m pytest tests/test_review_workflow.py -q -p no:warnings` -> `.....` 5 passed (approve/reject/amend persist status and a ReviewDecision audit row; unknown finding 404; invalid decision 422).
- T22: `cd backend; python -m pytest tests/test_code_rule_set.py -q -p no:warnings` -> `....` 4 passed (every detector check ID has a documented title/remediation; Semgrep rules reference known IDs).
- T23: `cd backend; python -m pytest tests/test_local_scan.py -q -p no:warnings` -> `..` 2 passed (local checkout scanned read-only with SEC-001/PD-002/BHV-003; seeded offline inventory works).
- T24: `cd backend; python -m pytest tests/test_scan_api.py -q -p no:warnings` -> `..` 2 passed (scan job starts and completes; /analysis returns prioritised code-analyst view).
- T25: `cd backend; python -m pytest tests/test_code_analyst.py -q -p no:warnings` -> `..` 2 passed (analysis sorted by severity; SEC-001 has evidence + remediation + human review flag; empty input handled).
- T26: `/repo-scans/{job_id}/analysis` endpoint wired in `backend/app/api/repo_scans.py`; tested by `test_scan_api.py` 2 passed.
- T27: `cd backend; python -m pytest tests/test_cross_check.py -q -p no:warnings` -> `...` 3 passed (code_without_policy / covered_by_policy / policy_without_code rows; every row requires human review).
- T28: `cd frontend; npm test 2>&1` -> 3 passed (sidebar nav, 3-step wizard, severity badge shows text + colour); `npm run build 2>&1` -> built in 1.39s (159.71 kB JS, 14.91 kB CSS).
- T29: `python scripts/evaluate_gold.py` -> `precision=1.0 recall=1.0 f1=1.0 top1=1.0` (6 gold cases, 114 rules); metrics written to `rules/gold/metrics.json`; `pytest scripts/tests/test_evaluate_gold.py` -> 1 passed (baseline >=0.8).
- T30: `python scripts/demo.py --scan` -> full loop offline (profile, document findings, human approval, repo scan); writes `docs/overnight/DEMO_RESULTS.json`; `pytest scripts/tests/test_demo.py` -> 1 passed.
- Full backend suite after T17: `python -m pytest tests -q` -> 163 passed, 1 skipped.

## Test disputes

None

## Ideas (not built)

None

---

## Morning report

Not yet generated.