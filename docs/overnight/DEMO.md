# Overnight demo

This demo runs the whole local loop with no cloud accounts, no keys, and no
external services:

1. Save a small-business profile.
2. Upload a data-protection policy (TXT/PDF/DOCX).
3. Screen it deterministically against the seeded rule library.
4. Persist findings and approve one as a human reviewer.
5. Optionally scan a repo read-only with the seeded offline inventory.

```bash
python scripts/demo.py          # document loop
python scripts/demo.py --scan   # document + code scan
```

Expected output shape:

```json
{
  "profile_id": "PROF...",
  "document": {"filename": "data-protection-policy.txt", "finding_count": 7},
  "persisted_findings": 7,
  "review": {"status": "approved"},
  "scan": {"status": "completed", "finding_count": 8},
  "disclaimer": "Machine-generated. Not legal advice."
}
```

## What it proves

- The backend starts with a temporary SQLite database and seeds itself.
- Document findings carry rule ids, excerpts, and `requires_human_review`.
- Review decisions persist and change finding status.
- Repo scanning is static and read-only; repository code is never executed.
- Every path works with the LLM, Pinecone, LangSmith, and GitHub unavailable.

## Limits

- Rules are a fallback extraction (114 quotable rules, not the 300 target). See
  `rules/regulations/SHORTFALL.md`.
- Clause matching is deterministic keyword overlap, not a legal analysis.
- The repo scan uses the seeded inventory unless `GITHUB_TOKEN` and network
  access are available.
