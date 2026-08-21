from typing import Literal, Optional
from pydantic import BaseModel, Field

class SensorReading(BaseModel):
    asset_id: str = Field(default="MOTOR-001", min_length=1)
    tensao_V: float = Field(ge=0, le=1000)
    corrente_A: float = Field(ge=0, le=1000)
    temperatura_C: float = Field(ge=-50, le=300)
    rotacao_RPM: float = Field(ge=0, le=20000)
    vibracao_mm_s: float = Field(ge=0, le=100)
    pressao_bar: float = Field(default=4.5, ge=0, le=100)
    eficiencia_pct: float = Field(default=91.5, ge=0, le=100)
    harmonicos_thd: float = Field(default=2.2, ge=0, le=100)
    corrente_partida_A: float = Field(default=44.2, ge=0, le=5000)
    model_mode: Literal["classical", "quantum", "compare"] = "classical"

class ModelResult(BaseModel):
    anomaly: bool
    status: str
    maintenance_class: int
    maintenance_label: str
    failure_risk: float
    confidence: float
    model: str
    backend: str
    latency_ms: float
    qubits: Optional[int] = None

class PredictionResponse(BaseModel):
    asset_id: str
    timestamp: str
    requested_mode: str
    primary: ModelResult
    classical: Optional[ModelResult] = None
    quantum: Optional[ModelResult] = None
    agreement: Optional[bool] = None
    note: Optional[str] = None
