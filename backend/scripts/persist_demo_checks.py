"""Screen and persist all demo policies into the SQLite database."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.db.local_store import init_db

init_db()
client = TestClient(app)

demo_dir = os.path.join(os.path.dirname(__file__), "demo_policies")
count = 0
for fname in sorted(os.listdir(demo_dir)):
    if fname.endswith(".pdf"):
        fpath = os.path.join(demo_dir, fname)
        with open(fpath, "rb") as f:
            pdf_bytes = f.read()
        r = client.post(
            "/api/v1/document-checks",
            files={"file": (fname, pdf_bytes, "application/pdf")},
            data={"jurisdiction": "IN"},
        )
        data = r.json()
        findings_cnt = len(data.get("findings", []))
        print("Screened and saved %s: status=%d, findings=%d" % (fname, r.status_code, findings_cnt))
        count += findings_cnt

print("\nTotal findings from policy documents saved: %d" % count)
