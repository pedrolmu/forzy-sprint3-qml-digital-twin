from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ingestion.forzy_real import load_forzy_real, dataset_summary

df = load_forzy_real()
s = dataset_summary(df)
assert s["rows"] == 7183, f"Esperado 7183 linhas válidas; obtido {s['rows']}"
assert s["missing_numeric"] == 0
assert df["timestamp"].is_monotonic_increasing
print("OK — CSV real FORZY validado")
print(f"Leituras: {s['rows']}")
print(f"Período: {s['start']} -> {s['end']}")
for k,v in s["stats"].items():
    print(f"{k}: min={v['min']} mean={v['mean']} max={v['max']}")
