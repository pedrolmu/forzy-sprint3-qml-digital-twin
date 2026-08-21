from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

from app.core.config import ROOT_DIR

REAL_FORZY_PATH = ROOT_DIR / "data" / "forzy_real.csv"
REAL_COLUMNS = [
    "timestamp", "port1_pdi_bytes", "port2_pdi_bytes",
    "port1_velocidade", "port1_aceleracao", "port1_temperatura",
    "port2_velocidade", "port2_aceleracao", "port2_temperatura",
]

# Valores nominais vindos do pipeline consolidado do Sprint 2.
SPRINT2_NOMINAL = {
    "tensao_V": 220.08,
    "corrente_A": 10.53,
    "rotacao_RPM": 1469.55,
    "pressao_bar": 4.5,
    "eficiencia_pct": 91.5,
    "harmonicos_thd": 2.2,
    "corrente_partida_A": 44.2,
}


def load_forzy_real(path: Path | str = REAL_FORZY_PATH) -> pd.DataFrame:
    """Lê o CSV FORZY preservando o arquivo original.

    O arquivo exportado possui 3 linhas de metadados/cabeçalho e separador ';'.
    As unidades de velocidade/aceleração não são inventadas aqui: mantemos os
    nomes exatamente como variáveis de origem. Temperatura também é tratada
    como valor numérico da fonte, embora o contexto industrial indique temperatura.
    """
    path = Path(path)
    df = pd.read_csv(
        path,
        sep=";",
        header=None,
        skiprows=3,
        names=REAL_COLUMNS,
        dtype={"port1_pdi_bytes": "string", "port2_pdi_bytes": "string"},
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    numeric = REAL_COLUMNS[3:]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["timestamp", *numeric]).reset_index(drop=True)
    return df


def dataset_summary(df: pd.DataFrame | None = None) -> dict:
    if df is None:
        df = load_forzy_real()
    numeric = REAL_COLUMNS[3:]
    stats = {}
    for col in numeric:
        s = df[col]
        stats[col] = {
            "min": round(float(s.min()), 4),
            "mean": round(float(s.mean()), 4),
            "max": round(float(s.max()), 4),
        }
    return {
        "source": "CSV real FORZY",
        "rows": int(len(df)),
        "start": df["timestamp"].min().isoformat(),
        "end": df["timestamp"].max().isoformat(),
        "missing_numeric": int(df[numeric].isna().sum().sum()),
        "stats": stats,
    }


def row_as_source_dict(row: pd.Series, index: int) -> dict:
    return {
        "source_index": int(index),
        "timestamp": pd.Timestamp(row["timestamp"]).isoformat(),
        "port1": {
            "velocidade": float(row["port1_velocidade"]),
            "aceleracao": float(row["port1_aceleracao"]),
            "temperatura": float(row["port1_temperatura"]),
        },
        "port2": {
            "velocidade": float(row["port2_velocidade"]),
            "aceleracao": float(row["port2_aceleracao"]),
            "temperatura": float(row["port2_temperatura"]),
        },
    }


def adapt_for_sprint2(row: pd.Series, index: int, model_mode: str = "classical") -> tuple[dict, dict]:
    """Adapta uma leitura real FORZY ao contrato legado do modelo do Sprint 2.

    Apenas as variáveis presentes no CSV são tratadas como medidas reais.
    - temperatura_C: maior temperatura entre as duas portas (medida real);
    - vibracao_mm_s: proxy operacional = maior 'velocidade' da fonte.

    Demais features são valores nominais de referência do Sprint 2, pois o CSV
    real não traz tensão, corrente, RPM, pressão, eficiência, THD ou corrente de partida.
    Essa limitação é devolvida em metadata para rastreabilidade e governança.
    """
    source = row_as_source_dict(row, index)
    payload = {
        "asset_id": "FORZY-REAL-01",
        **SPRINT2_NOMINAL,
        "temperatura_C": float(max(row["port1_temperatura"], row["port2_temperatura"])),
        "vibracao_mm_s": float(max(row["port1_velocidade"], row["port2_velocidade"])),
        "model_mode": model_mode,
    }
    metadata = {
        "source": "CSV real FORZY",
        "source_index": int(index),
        "source_timestamp": source["timestamp"],
        "measured_fields_used": ["temperatura_C", "vibracao_mm_s (proxy da maior velocidade da fonte)"],
        "nominal_reference_fields": list(SPRINT2_NOMINAL.keys()),
        "governance_warning": (
            "Compatibilidade experimental: o CSV FORZY não contém todas as features usadas no Sprint 2. "
            "Valores elétricos/processuais ausentes são preenchidos com referências nominais do Sprint 2; "
            "a saída não deve ser interpretada como diagnóstico de produção."
        ),
        "raw_reading": source,
    }
    return payload, metadata
