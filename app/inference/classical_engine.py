from __future__ import annotations
import time
import joblib
import numpy as np
from app.core.config import MODEL_DIR, FEATURE_COLUMNS

MAINTENANCE_LABELS = {0: "NORMAL", 1: "ALERTA", 2: "CRITICO"}

class ClassicalEngine:
    def __init__(self):
        from app.inference.train_models import train_classical
        train_classical(force=False)
        self.scaler = joblib.load(MODEL_DIR/"scaler.joblib")
        self.pca = joblib.load(MODEL_DIR/"pca.joblib")
        self.anomaly_model = joblib.load(MODEL_DIR/"rf_anomaly.joblib")
        self.maintenance_model = joblib.load(MODEL_DIR/"gb_maintenance.joblib")

    def transform(self, features_df):
        x = features_df[FEATURE_COLUMNS]
        return self.pca.transform(self.scaler.transform(x))

    def predict(self, features_df):
        t0 = time.perf_counter()
        xp = self.transform(features_df)
        anomaly = int(self.anomaly_model.predict(xp)[0])
        ap = self.anomaly_model.predict_proba(xp)[0]
        confidence_a = float(np.max(ap))
        maint = int(self.maintenance_model.predict(xp)[0])
        mp = self.maintenance_model.predict_proba(xp)[0]
        classes = list(self.maintenance_model.classes_)
        probs = {int(c): float(p) for c,p in zip(classes, mp)}
        risk = min(1.0, probs.get(1,0)*0.55 + probs.get(2,0)*1.0)
        confidence = float((confidence_a + np.max(mp))/2)
        elapsed = (time.perf_counter()-t0)*1000
        return {
            "anomaly": bool(anomaly),
            "status": "ANOMALIA" if anomaly else "NORMAL",
            "maintenance_class": maint,
            "maintenance_label": MAINTENANCE_LABELS.get(maint, str(maint)),
            "failure_risk": round(risk,4),
            "confidence": round(confidence,4),
            "model": "RandomForest + GradientBoosting",
            "backend": "CPU / scikit-learn",
            "latency_ms": round(elapsed,3),
            "qubits": None,
        }
