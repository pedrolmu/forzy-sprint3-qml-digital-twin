from app.core import runtime  # noqa: F401
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.schemas import SensorReading, PredictionResponse
from app.database.db import init_db, save_prediction, history

_engine = None
_real_cache = None


def get_engine():
    """Carrega o HybridEngine so na primeira inferencia (nao no import do modulo)."""
    global _engine
    if _engine is None:
        from app.inference.hybrid_engine import HybridEngine
        _engine = HybridEngine()
    return _engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="FORZY Digital Twin QML API",
    version="3.1.0",
    description=(
        "API hibrida classico/quantica para Digital Twin industrial. Integra o pipeline do Sprint 2 "
        "e o CSV real FORZY do Sprint 3 com rastreabilidade das adaptacoes."
    ),
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def real_df():
    global _real_cache
    if _real_cache is None:
        from app.ingestion.forzy_real import load_forzy_real
        _real_cache = load_forzy_real()
    return _real_cache

@app.get("/")
def root():
    return {
        "service": "FORZY Digital Twin QML API", "version": "3.1.0", "docs": "/docs",
        "real_data": "/forzy/summary",
    }

@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}

@app.post("/predict", response_model=PredictionResponse)
def predict(reading: SensorReading):
    payload = reading.model_dump()
    result = get_engine().predict(payload)
    ts = save_prediction(reading.asset_id, reading.model_mode, payload, result)
    return {"asset_id": reading.asset_id, "timestamp": ts, "requested_mode": reading.model_mode, **result}

@app.get("/history")
def get_history(limit: int = Query(50, ge=1, le=1000), asset_id: str | None = None):
    return history(limit=limit, asset_id=asset_id)

@app.get("/forzy/summary")
def forzy_summary():
    from app.ingestion.forzy_real import dataset_summary
    return dataset_summary(real_df())

@app.get("/forzy/latest")
def forzy_latest():
    from app.ingestion.forzy_real import row_as_source_dict
    df = real_df()
    return row_as_source_dict(df.iloc[-1], len(df) - 1)

@app.get("/forzy/reading/{index}")
def forzy_reading(index: int):
    from app.ingestion.forzy_real import row_as_source_dict
    df = real_df()
    if index < 0 or index >= len(df):
        raise HTTPException(status_code=404, detail=f"Indice invalido. Faixa: 0..{len(df)-1}")
    return row_as_source_dict(df.iloc[index], index)

@app.get("/forzy/series")
def forzy_series(limit: int = Query(250, ge=10, le=2000)):
    df = real_df().tail(limit)
    rows = []
    for i, r in df.iterrows():
        rows.append({
            "source_index": int(i), "timestamp": r["timestamp"].isoformat(),
            "p1_vel": float(r["port1_velocidade"]), "p1_acc": float(r["port1_aceleracao"]), "p1_temp": float(r["port1_temperatura"]),
            "p2_vel": float(r["port2_velocidade"]), "p2_acc": float(r["port2_aceleracao"]), "p2_temp": float(r["port2_temperatura"]),
        })
    return rows

@app.post("/forzy/predict/{index}")
def forzy_predict(index: int, mode: str = Query("compare", pattern="^(classical|quantum|compare)$")):
    from app.ingestion.forzy_real import adapt_for_sprint2
    df = real_df()
    if index < 0 or index >= len(df):
        raise HTTPException(status_code=404, detail=f"Indice invalido. Faixa: 0..{len(df)-1}")
    payload, adapter = adapt_for_sprint2(df.iloc[index], index=index, model_mode=mode)
    result = get_engine().predict(payload)
    ts = save_prediction(payload["asset_id"], mode, payload, result)
    return {
        "asset_id": payload["asset_id"], "timestamp": ts, "requested_mode": mode,
        "data_adapter": adapter, **result,
    }
