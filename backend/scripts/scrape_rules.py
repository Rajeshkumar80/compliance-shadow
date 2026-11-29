"""Persist DuckDuckGo-scraped candidate rules into the local rule library.

Usage:  python scripts/scrape_rules.py

Candidates are inserted once (idempotent by rule_id) with status
``candidate`` and source evidence. They are not reviewed law.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session  # noqa: E402

from app.db.local_store import DEFAULT_ORG_ID, SessionLocal, init_db  # noqa: E402
from app.db.models import RegulatoryRule, RuleEvidence  # noqa: E402
from app.ingestion.rule_scraper import scrape_candidates  # noqa: E402


def save_candidates(session: Session, candidates: list[dict]) -> int:
    """Insert unseen candidates; return how many rules were inserted."""
    inserted = 0
    for candidate in candidates:
        rule = candidate["rule"]
        exists = (
            session.query(RegulatoryRule)
            .filter_by(rule_id=rule["rule_id"], version_label=rule["version_label"])
            .first()
        )
        if exists is not None:
            continue
        session.add(RegulatoryRule(organisation_id=DEFAULT_ORG_ID, **rule))
        session.add(
            RuleEvidence(
                organisation_id=DEFAULT_ORG_ID,
                rule_id=rule["rule_id"],
                **candidate["evidence"],
            )
        )
        inserted += 1
    session.commit()
    return inserted


def main() -> int:
    init_db()
    candidates = scrape_candidates()
    with SessionLocal() as session:
        inserted = save_candidates(session, candidates)
    seeded = sum(1 for candidate in candidates if candidate["seeded"])
    print(f"Candidates found: {len(candidates)}")
    print(f"Inserted:         {inserted}")
    print(f"Already present:  {len(candidates) - inserted}")
    if seeded:
        print(
            f"Offline fallback used for {seeded} candidate(s); "
            "source URLs and snippets are seeded samples."
        )
    print("All scraped rules have status 'candidate' and need human review.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
