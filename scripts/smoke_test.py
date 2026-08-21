from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

"""Teste rápido sem depender do discovery de plugins do pytest.
Uso: python scripts/smoke_test.py
"""
import sys
from fastapi.testclient import TestClient
from app.api.main import app

client = TestClient(app)
checks = []

def check(name, fn):
    try:
        fn(); checks.append((name, True, "OK"))
        print(f"[OK] {name}")
    except Exception as exc:
        checks.append((name, False, repr(exc)))
        print(f"[FALHA] {name}: {exc}")

check("GET /health", lambda: (_ for _ in ()).throw(AssertionError()) if client.get('/health').status_code != 200 else None)

def summary():
    r=client.get('/forzy/summary'); assert r.status_code==200; b=r.json(); assert b['rows']==7183; assert b['missing_numeric']==0
check("CSV real /forzy/summary", summary)

def latest():
    r=client.get('/forzy/latest'); assert r.status_code==200; assert 'port1' in r.json()
check("Leitura real /forzy/latest", latest)

def classical():
    p={"asset_id":"SMOKE-001","tensao_V":220,"corrente_A":10.5,"temperatura_C":56,"rotacao_RPM":1470,
       "vibracao_mm_s":1.2,"pressao_bar":4.5,"eficiencia_pct":91.5,"harmonicos_thd":2.2,"corrente_partida_A":44.2,"model_mode":"classical"}
    r=client.post('/predict',json=p); assert r.status_code==200; b=r.json(); assert b['primary']['model']; assert 0<=b['primary']['failure_risk']<=1
check("Inferência clássica /predict", classical)

def qfallback():
    # auto executa Qiskit se disponível, fallback identificado se não estiver.
    r=client.post('/forzy/predict/100?mode=quantum'); assert r.status_code==200; b=r.json(); assert b['primary']['qubits']==4; assert b['data_adapter']['source']=='CSV real FORZY'
check("Inferência QML /forzy/predict", qfallback)

def history():
    r=client.get('/history?limit=10'); assert r.status_code==200; assert isinstance(r.json(), list); assert len(r.json())>=1
check("Persistência SQLite /history", history)

failed=[x for x in checks if not x[1]]
print("\nResumo:", f"{len(checks)-len(failed)}/{len(checks)} checks aprovados")
if failed:
    sys.exit(1)
