"""Dump every GET endpoint from the SYNTHETIC dataset to frontend/public/demo/bundle.json so the UI
can be demonstrated with no backend. Always forces demo data (never touches live outputs)."""
import json, os, sys
from pathlib import Path
os.environ["SUHARA_DATA_MODE"] = "demo"
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "backend"))
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app); b = {}
def g(p): b[p] = c.get("/api" + p).json()
for p in ["/health", "/routes", "/forecast", "/occupancy", "/cancellations", "/revenue", "/diagnosis", "/scenarios",
          "/data-quality", "/model-performance", "/recommendations"]: g(p)
for h in (7, 14, 30): g(f"/overview?horizon={h}")
for r in b["/routes"]["routes"]: g(f"/routes/{r['id']}")
for i in b["/recommendations"]["items"]:
    g(f"/evidence/{i['id']}"); g(f"/recommendations/{i['id']}")
assert b["/health"]["mode"] == "DEMO"
d = ROOT / "frontend/public/demo"; d.mkdir(parents=True, exist_ok=True)
(d / "bundle.json").write_text(json.dumps(b, separators=(",", ":")))
print("bundle", len(b), "paths", (d / "bundle.json").stat().st_size // 1024, "KB")
