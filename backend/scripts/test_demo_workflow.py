"""Integration test: test full document check workflow with demo policies."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.local_store import init_db, SessionLocal, DEFAULT_ORG_ID
from app.repository.local_repository import LocalRepository
from app.compliance.document_check import check_document

import fitz

def test_policy(pdf_path: str, jurisdiction: str = "IN") -> None:
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()

    db = SessionLocal()
    repo = LocalRepository(db)
    try:
        result = check_document(
            text=text,
            filename=os.path.basename(pdf_path),
            source_format="pdf",
            repository=repo,
            organisation_id=DEFAULT_ORG_ID,
            jurisdiction=jurisdiction,
        )
        print(f"\n{'='*60}")
        print(f"FILE: {os.path.basename(pdf_path)}")
        print(f"Text: {len(text)} chars | Rules considered: {result['rules_considered']} | Findings: {len(result['findings'])}")
        breaches = [f for f in result["findings"] if f["finding_type"] == "limit_breach"]
        related = [f for f in result["findings"] if f["finding_type"] == "related_rule"]
        print(f"  Limit breaches: {len(breaches)} | Related rules: {len(related)}")
        for f in result["findings"]:
            has_url = "✅" if f.get("source_url") else "❌"
            print(f"  {has_url} [{f['finding_type']}][{f['severity']}] {f['rule_id']}: {(f['rule_title'] or '')[:55]}")
            if f.get("clause_reference"):
                print(f"       Clause: {f['clause_reference'][:70]}")
            if f.get("source_url"):
                print(f"       Source: {f['source_url'][:70]}")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    demo_dir = os.path.join(os.path.dirname(__file__), "demo_policies")
    for fname in sorted(os.listdir(demo_dir)):
        if fname.endswith(".pdf"):
            test_policy(os.path.join(demo_dir, fname))
    print("\n\n✅ All tests complete!")
