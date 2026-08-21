from __future__ import annotations
import numpy as np
import pandas as pd
from app.core.config import SEED


def injetar_ruido(sinal: np.ndarray, snr_db: float) -> np.ndarray:
    potencia_sinal = np.mean(sinal ** 2)
    potencia_ruido = potencia_sinal / (10 ** (snr_db / 10))
    ruido = np.random.normal(0, np.sqrt(potencia_ruido), len(sinal))
    return sinal + ruido


def generate_sprint2_dataset(n_samples: int = 5200) -> pd.DataFrame:
    """Reproduz a lógica-base do notebook entregue no Sprint 2."""
    np.random.seed(SEED)
    timestamps = pd.date_range(start="2026-01-01", periods=n_samples, freq="min")
    tensao = np.random.normal(220.08, 4.39, n_samples)
    corrente = np.random.normal(10.53, 2.10, n_samples)
    temperatura = np.random.normal(52.29, 8.49, n_samples)
    rotacao = np.random.normal(1469.55, 77.51, n_samples)
    vibracao = np.random.normal(1.12, 0.57, n_samples)
    pressao_bar = np.random.normal(4.5, 0.6, n_samples)
    eficiencia_pct = np.random.normal(91.5, 2.5, n_samples)
    harmonicos_thd = np.random.normal(2.2, 0.4, n_samples)
    corrente_partida_A = np.random.normal(44.2, 3.8, n_samples)

    temperatura += np.linspace(0, 7.5, n_samples)
    temperatura = injetar_ruido(temperatura, 20)
    vibracao = injetar_ruido(vibracao, 15)

    anomalia = np.zeros(n_samples, dtype=int)
    estado_manutencao = np.zeros(n_samples, dtype=int)
    for i in range(n_samples):
        if temperatura[i] > 65.0 and vibracao[i] > 1.8:
            anomalia[i] = 1
            estado_manutencao[i] = 2
        elif temperatura[i] > 55.0 or pressao_bar[i] > 5.2 or harmonicos_thd[i] > 2.7:
            if np.random.rand() > 0.15:
                anomalia[i] = 1
                estado_manutencao[i] = 1

    df = pd.DataFrame({
        "timestamp": timestamps,
        "tensao_V": tensao,
        "corrente_A": corrente,
        "temperatura_C": temperatura,
        "rotacao_RPM": rotacao,
        "vibracao_mm_s": vibracao,
        "pressao_bar": pressao_bar,
        "eficiencia_pct": eficiencia_pct,
        "harmonicos_thd": harmonicos_thd,
        "corrente_partida_A": corrente_partida_A,
        "anomalia": anomalia,
        "estado_manutencao": estado_manutencao,
    })
    return engineer_features(df)


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["RMS_vibracao"] = df["vibracao_mm_s"].rolling(10, min_periods=1).apply(
        lambda x: np.sqrt(np.mean(x**2)), raw=True
    )
    df["curtose_corrente"] = df["corrente_A"].rolling(10, min_periods=1).apply(
        lambda x: (np.mean((x-np.mean(x))**4)/(np.var(x)**2 + 1e-5))-3, raw=True
    )
    from scipy.fft import fft
    sinal_fft = np.abs(fft(df["vibracao_mm_s"].values))
    df["entropia_espectral"] = np.log(sinal_fft + 1e-5) * 0.05
    return df


def single_reading_features(payload: dict, history: pd.DataFrame | None = None) -> pd.DataFrame:
    """Converte uma leitura online para as mesmas 12 features do Sprint 2.

    RMS e curtose usam uma janela curta com histórico quando disponível.
    A feature espectral usa uma aproximação local estável quando há apenas uma leitura.
    """
    row = {k: float(v) for k,v in payload.items() if k not in {"asset_id", "model_mode"}}
    if history is not None and not history.empty:
        temp = pd.concat([history.tail(9), pd.DataFrame([row])], ignore_index=True)
    else:
        temp = pd.DataFrame([row])
    vib = temp["vibracao_mm_s"].astype(float).values
    cur = temp["corrente_A"].astype(float).values
    rms = float(np.sqrt(np.mean(vib**2)))
    kurt = float((np.mean((cur-cur.mean())**4)/(np.var(cur)**2 + 1e-5))-3)
    # Para streaming de ponto único, usa magnitude local como proxy determinística da feature FFT global.
    spectral = float(np.log(abs(vib[-1]) + 1e-5) * 0.05)
    row.update({"RMS_vibracao": rms, "curtose_corrente": kurt, "entropia_espectral": spectral})
    return pd.DataFrame([row])
