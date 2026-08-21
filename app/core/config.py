from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
MODEL_DIR = ROOT_DIR / "models"
RESULTS_DIR = ROOT_DIR / "results"
DB_PATH = DATA_DIR / "forzy_predictions.db"
DATASET_PATH = DATA_DIR / "forzy_sensor_data.csv"
REAL_DATASET_PATH = DATA_DIR / "forzy_real.csv"
SEED = 42
N_QUBITS = 4
QUANTUM_TRAIN_SIZE = 120
FEATURE_COLUMNS = [
    "tensao_V", "corrente_A", "temperatura_C", "rotacao_RPM", "vibracao_mm_s",
    "pressao_bar", "eficiencia_pct", "harmonicos_thd", "corrente_partida_A",
    "RMS_vibracao", "curtose_corrente", "entropia_espectral",
]
