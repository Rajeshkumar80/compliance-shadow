# Shortfall Analysis

Total rules: 114 (target: 300)
Shortfall: 186

## Why the target was not met

- The local LLM (Ollama at http://localhost:11434) was unreachable, so the extraction pipeline ran in deterministic fallback mode.
- Deterministic extraction only keeps verbatim duty sentences from the 11 sources that fetched successfully; 34 of 45 sources failed with SSL, HTTP 403, or HTTP 404 (see rules/sources_cache/FETCH_LOG.csv).
- DGFT pages returned a JavaScript shell with no obligation text, and one CERT-In PDF was a 61-character stub.
- Definitional, commencement, and table-of-contents sentences were discarded instead of being padded into rules. Every retained rule has a verbatim source quote and needs_review=true.

## Per Authority

- CERT-IN: 3
- RBI: 111

## To close the gap

Re-run `python scripts/fetch_sources.py` on a network that can reach the blocked official sites, then `python scripts/extract_rules.py --mode auto` with Ollama running (`ollama serve`, `ollama pull qwen2.5:7b-instruct`).
