from fastapi.testclient import TestClient
from app.api.main import app

client = TestClient(app)

def sample(mode="classical"):
    return {"asset_id":"TEST-001","tensao_V":220,"corrente_A":10.5,"temperatura_C":56,"rotacao_RPM":1470,
            "vibracao_mm_s":1.2,"pressao_bar":4.5,"eficiencia_pct":91.5,"harmonicos_thd":2.2,
            "corrente_partida_A":44.2,"model_mode":mode}

def test_health():
    assert client.get("/health").status_code == 200

def test_classical_prediction():
    r=client.post("/predict",json=sample())
    assert r.status_code==200
    body=r.json(); assert body["primary"]["model"]; assert 0 <= body["primary"]["failure_risk"] <= 1

def test_real_forzy_summary():
    r=client.get("/forzy/summary"); assert r.status_code==200
    b=r.json(); assert b["rows"]==7183; assert b["missing_numeric"]==0

def test_real_forzy_prediction():
    r=client.post("/forzy/predict/10?mode=classical"); assert r.status_code==200
    b=r.json(); assert b["data_adapter"]["source"]=="CSV real FORZY"
