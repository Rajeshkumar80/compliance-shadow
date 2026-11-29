"""Test the HTTP API layer using FastAPI TestClient."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.db.local_store import init_db

init_db()
client = TestClient(app)

# Health check
r = client.get("/health")
print("Health:", r.status_code, r.json())

# Test document check API with food policy PDF
pdf_path = os.path.join(os.path.dirname(__file__), "demo_policies", "NutriPure_Foods_Policy.pdf")
with open(pdf_path, "rb") as f:
    pdf_bytes = f.read()

r = client.post(
    "/api/v1/document-checks",
    files={"file": ("NutriPure_Foods_Policy.pdf", pdf_bytes, "application/pdf")},
    data={"jurisdiction": "IN"},
)
print("Document Check status:", r.status_code)
if r.status_code == 200:
    data = r.json()
    print("check_id:", data["check_id"])
    print("rules_considered:", data["rules_considered"])
    print("findings:", len(data["findings"]))
    for finding in data["findings"][:4]:
        print("  [%s][%s] %s: %s" % (
            finding["finding_type"],
            finding["severity"],
            finding["rule_id"],
            (finding.get("rule_title") or "")[:50],
        ))
        print("    source_url:", (finding.get("source_url") or "None")[:70])
        print("    clause_ref:", (finding.get("clause_reference") or "None")[:60])
else:
    print("Error:", r.text[:500])

# Also test with the IT policy (has CERT-In + DPDPA breaches)
it_path = os.path.join(os.path.dirname(__file__), "demo_policies", "CloudNova_IT_DataPolicy.pdf")
with open(it_path, "rb") as f:
    it_bytes = f.read()

r2 = client.post(
    "/api/v1/document-checks",
    files={"file": ("CloudNova_IT_DataPolicy.pdf", it_bytes, "application/pdf")},
    data={"jurisdiction": "IN"},
)
print("\nIT Policy status:", r2.status_code)
if r2.status_code == 200:
    data2 = r2.json()
    breaches = [f for f in data2["findings"] if f["finding_type"] == "limit_breach"]
    print("LIMIT BREACHES:", len(breaches))
    for b in breaches:
        print("  BREACH [%s]: %s" % (b["rule_id"], (b.get("rule_title") or "")[:60]))
        print("    Explanation:", b["explanation"][:120])
        print("    Source:", (b.get("source_url") or "MISSING"))

print("\n✅ API test complete!")
