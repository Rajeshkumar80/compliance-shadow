# Shortfall Analysis

Total rules: 141 (target: 350)
Shortfall: 209

## Why the target was not met

- The extraction pipeline ran in `auto` mode against local Ollama (`qwen2.5:7b-instruct`), extracting 6 rules via LLM before timing out on chunk 14 of `Scripts-BS_ViewMasDirections.aspx-218a12e1.txt` and switching to deterministic fallback for the remaining files.
- 36 of 48 source URLs failed with SSL, HTTP 403, or HTTP 404 (plus 2 PFRDA URLs skipped due to `robots.txt`; see `rules/sources_cache/FETCH_LOG.csv`).
- DGFT pages returned a JavaScript shell with no obligation text, and one CERT-In PDF (`CERT-In_Directions_18.04.2023.pdf`) was a 61-character stub.
- Definitional, commencement, and table-of-contents sentences were discarded instead of being padded into rules. Every retained rule has a verbatim `source_quote` (`quote_check_pass_rate`: 100.0%).

## Per Authority

- CERT-In: 3 (cyber)
- RBI: 138 (financial)

## To close the gap

Re-run `python scripts/fetch_sources.py` on a network that can reach the blocked official sites (MCA, India Code, CBIC, SEBI, FSSAI, Labour), then run `python scripts/extract_rules.py --mode auto` with a faster LLM endpoint or higher timeout.
