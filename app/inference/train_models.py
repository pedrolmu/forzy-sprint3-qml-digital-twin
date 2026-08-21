from __future__ import annotations
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from app.core.config import DATASET_PATH, MODEL_DIR, FEATURE_COLUMNS, SEED, QUANTUM_TRAIN_SIZE
from app.inference.data_pipeline import generate_sprint2_dataset


def ensure_dataset() -> pd.DataFrame:
    if DATASET_PATH.exists():
        return pd.read_csv(DATASET_PATH, parse_dates=["timestamp"])
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = generate_sprint2_dataset()
    df.to_csv(DATASET_PATH, index=False)
    return df


def train_classical(force: bool = False):
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    targets = [MODEL_DIR/"scaler.joblib", MODEL_DIR/"pca.joblib", MODEL_DIR/"rf_anomaly.joblib", MODEL_DIR/"gb_maintenance.joblib"]
    if all(p.exists() for p in targets) and not force:
        return
    from sklearn.decomposition import PCA
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import MinMaxScaler
    df = ensure_dataset()
    X = df[FEATURE_COLUMNS]
    y_a = df["anomalia"].astype(int)
    y_m = df["estado_manutencao"].astype(int)
    scaler = MinMaxScaler(feature_range=(-np.pi, np.pi))
    Xs = scaler.fit_transform(X)
    pca = PCA(n_components=4, random_state=SEED)
    Xp = pca.fit_transform(Xs)

    Xtr, Xte, ytr, yte = train_test_split(Xp, y_a, test_size=.2, stratify=y_a, random_state=SEED)
    rf = RandomForestClassifier(n_estimators=220, random_state=SEED, class_weight="balanced")
    rf.fit(Xtr, ytr)

    Xtrm, Xtem, ytrm, ytem = train_test_split(Xp, y_m, test_size=.2, stratify=y_m, random_state=SEED)
    gb = GradientBoostingClassifier(random_state=SEED)
    gb.fit(Xtrm, ytrm)

    joblib.dump(scaler, MODEL_DIR/"scaler.joblib")
    joblib.dump(pca, MODEL_DIR/"pca.joblib")
    joblib.dump(rf, MODEL_DIR/"rf_anomaly.joblib")
    joblib.dump(gb, MODEL_DIR/"gb_maintenance.joblib")
    meta = {
        "source": "Sprint 2 FORZY",
        "features": FEATURE_COLUMNS,
        "pca_components": 4,
        "quantum_train_size": QUANTUM_TRAIN_SIZE,
        "note": "Modelos clássicos reproduzidos a partir do pipeline do notebook do Sprint 2."
    }
    (MODEL_DIR/"metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def prepare_quantum_training_data(force: bool = False):
    out = MODEL_DIR / "quantum_training.npz"
    if out.exists() and not force:
        return
    train_classical(force=False)
    df = ensure_dataset()
    scaler = joblib.load(MODEL_DIR/"scaler.joblib")
    pca = joblib.load(MODEL_DIR/"pca.joblib")
    Xp = pca.transform(scaler.transform(df[FEATURE_COLUMNS]))
    ya = df["anomalia"].astype(int).to_numpy()
    ym = df["estado_manutencao"].astype(int).to_numpy()

    from sklearn.model_selection import train_test_split
    # Amostra estratificada para reduzir custo do kernel quântico.
    Xa, _, ya_s, _ = train_test_split(Xp, ya, train_size=QUANTUM_TRAIN_SIZE, stratify=ya, random_state=SEED)
    Xm, _, ym_s, _ = train_test_split(Xp, ym, train_size=QUANTUM_TRAIN_SIZE, stratify=ym, random_state=SEED)
    np.savez_compressed(out, Xa=Xa, ya=ya_s, Xm=Xm, ym=ym_s)


def main():
    df = ensure_dataset()
    train_classical(force=True)
    prepare_quantum_training_data(force=True)
    print(f"OK: dataset={len(df)} linhas")
    print(f"OK: artefatos salvos em {MODEL_DIR}")

if __name__ == "__main__":
    main()
