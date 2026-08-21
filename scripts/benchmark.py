from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import time
import pandas as pd
from fastapi.testclient import TestClient
from app.api.main import app

client = TestClient(app)
rows=[]
indices=[100,500,1500,3000,5000,7000]
for mode in ["classical","quantum","compare"]:
    for idx in indices:
        t0=time.perf_counter()
        r=client.post(f"/forzy/predict/{idx}?mode={mode}")
        wall=(time.perf_counter()-t0)*1000
        if r.status_code==200:
            b=r.json(); p=b["primary"]
            rows.append({"mode":mode,"index":idx,"status":p["status"],"risk":p["failure_risk"],"confidence":p["confidence"],
                         "model_latency_ms":p["latency_ms"],"api_wall_ms":round(wall,3),"backend":p["backend"],"qubits":p.get("qubits")})
        else:
            rows.append({"mode":mode,"index":idx,"error":r.text})
out=pd.DataFrame(rows)
path=Path(__file__).resolve().parents[1]/"results"/"benchmark_results.csv"
path.parent.mkdir(exist_ok=True)
out.to_csv(path,index=False)
print(out.to_string(index=False))
if "model_latency_ms" in out:
    print("\nResumo de latência por modo:\n",out.groupby("mode")[["model_latency_ms","api_wall_ms"]].mean().round(3))
print(f"\nSalvo em: {path}")
