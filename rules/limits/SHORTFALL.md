# Regulatory Limits Shortfall Analysis

Total valid limits: 37 (target: 500)
Shortfall: 463

## Root Cause
- 39 of 56 official URLs in `rules/sources.yaml` failed to fetch (CBIC SSL certificate error, IndiaCode/MCA/MeitY/Labour/NPCI HTTP 403, SEBI/FSSAI/GST/TRAI HTTP 404, PFRDA/IRDAI disallowed by `robots.txt`).
- DGFT pages returned a JavaScript shell (`12,964` chars) with no statutory text.
- No limits were invented or padded; 100% of stored limits carry a verbatim `source_quote` from the 17 reachable official sources.
