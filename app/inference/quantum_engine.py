from __future__ import annotations
import os
import time
import numpy as np
from app.core.config import MODEL_DIR, N_QUBITS
from app.inference.classical_engine import ClassicalEngine, MAINTENANCE_LABELS

class QuantumUnavailable(RuntimeError):
    pass


FIT_CACHE = MODEL_DIR / "quantum_fit.joblib"


def _product_statevectors(X: np.ndarray) -> np.ndarray:
    """Fallback local determinístico: 4-qubit product-state angle encoding.

    Não é rotulado como Qiskit e existe somente para manter o produto demonstrável
    quando as dependências Qiskit ainda não foram instaladas.
    """
    states = []
    for x in np.asarray(X, dtype=float):
        psi = np.array([1.0 + 0j])
        for theta in x:
            q = np.array([np.cos(theta / 2), np.sin(theta / 2)], dtype=complex)
            psi = np.kron(psi, q)
        states.append(psi)
    return np.vstack(states)


def _fidelity_kernel(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    return np.abs(A @ B.conj().T) ** 2


class QuantumEngine:
    """Motor de kernel quântico com 4 qubits.

    backend_mode:
      - auto (default): usa Qiskit Aer quando instalado; senão usa fallback local explícito;
      - qiskit: exige Qiskit + Aer;
      - fallback: força emulador local analítico.

    O caminho Qiskit executa o ZZFeatureMap no AerSimulator statevector de fato.
    O fit do kernel (120+120 statevectors + SVC) é cacheado em disco para não
    repetir 240 transpilações a cada processo/requisição concorrente.
    """
    def __init__(self, backend_mode: str | None = None):
        self.backend_mode = (backend_mode or os.getenv("FORZY_QUANTUM_BACKEND", "auto")).lower()
        if self.backend_mode not in {"auto", "qiskit", "fallback"}:
            raise ValueError("FORZY_QUANTUM_BACKEND deve ser auto, qiskit ou fallback")
        from app.inference.train_models import prepare_quantum_training_data
        prepare_quantum_training_data(force=False)
        self.classical_transform = ClassicalEngine()
        data = np.load(MODEL_DIR / "quantum_training.npz")
        self.Xa, self.ya = data["Xa"], data["ya"]
        self.Xm, self.ym = data["Xm"], data["ym"]
        self._tqc_template = None
        self._init_backend()
        self._fit_models()

    def _init_backend(self):
        if self.backend_mode == "fallback":
            return self._init_fallback()
        try:
            from qiskit.circuit.library import ZZFeatureMap
            from qiskit import transpile
            from qiskit_aer import AerSimulator
            self.transpile = transpile
            self.aer = AerSimulator(method="statevector", shots=1, max_parallel_threads=1)
            self.feature_map = ZZFeatureMap(feature_dimension=N_QUBITS, reps=2, entanglement="linear")
            template = self.feature_map.copy()
            template.save_statevector()
            self._tqc_template = transpile(template, self.aer, optimization_level=1)
            self.backend_kind = "qiskit"
            self.backend_label = "Qiskit AerSimulator(statevector) + ZZFeatureMap"
        except Exception as exc:
            if self.backend_mode == "qiskit":
                raise QuantumUnavailable(
                    "Qiskit/Aer não disponível. Instale requirements.txt ou use FORZY_QUANTUM_BACKEND=auto."
                ) from exc
            self._init_fallback()

    def _init_fallback(self):
        self.backend_kind = "fallback"
        self.backend_label = "Emulador local NumPy (fallback explícito; NÃO é Qiskit)"
        self._tqc_template = None

    def _qiskit_statevectors(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=float)
        circuits = []
        for x in X:
            qc = self._tqc_template.assign_parameters([float(v) for v in x], inplace=False)
            circuits.append(qc)
        result = self.aer.run(circuits).result()
        states = []
        for i, qc in enumerate(circuits):
            try:
                sv = result.get_statevector(qc)
            except Exception:
                sv = result.get_statevector(i)
            states.append(np.asarray(sv, dtype=complex))
        return np.vstack(states)

    def _states(self, X: np.ndarray) -> np.ndarray:
        if self.backend_kind == "qiskit":
            return self._qiskit_statevectors(X)
        return _product_statevectors(X)

    def _cache_valid(self, blob: dict) -> bool:
        return (
            blob.get("backend_kind") == self.backend_kind
            and blob.get("n_qubits") == N_QUBITS
            and blob.get("na") == len(self.Xa)
            and blob.get("nm") == len(self.Xm)
            and np.array_equal(blob.get("ya"), self.ya)
            and np.array_equal(blob.get("ym"), self.ym)
        )

    def _fit_models(self):
        import joblib
        if FIT_CACHE.exists():
            try:
                blob = joblib.load(FIT_CACHE)
                if self._cache_valid(blob):
                    self.states_a = blob["states_a"]
                    self.states_m = blob["states_m"]
                    self.svc_a = blob["svc_a"]
                    self.svc_m = blob["svc_m"]
                    return
            except Exception:
                pass
        self.states_a = self._states(self.Xa)
        self.states_m = self._states(self.Xm)
        ka = _fidelity_kernel(self.states_a, self.states_a)
        km = _fidelity_kernel(self.states_m, self.states_m)
        from sklearn.svm import SVC
        self.svc_a = SVC(kernel="precomputed", probability=True, random_state=42)
        self.svc_m = SVC(kernel="precomputed", probability=True, random_state=42)
        self.svc_a.fit(ka, self.ya)
        self.svc_m.fit(km, self.ym)
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "backend_kind": self.backend_kind,
            "n_qubits": N_QUBITS,
            "na": len(self.Xa),
            "nm": len(self.Xm),
            "ya": self.ya,
            "ym": self.ym,
            "states_a": self.states_a,
            "states_m": self.states_m,
            "svc_a": self.svc_a,
            "svc_m": self.svc_m,
        }, FIT_CACHE)

    def predict(self, features_df):
        t0 = time.perf_counter()
        xp = self.classical_transform.transform(features_df)
        state = self._states(xp)
        ka = _fidelity_kernel(state, self.states_a)
        km = _fidelity_kernel(state, self.states_m)
        anomaly = int(self.svc_a.predict(ka)[0])
        ap = self.svc_a.predict_proba(ka)[0]
        maint = int(self.svc_m.predict(km)[0])
        mp = self.svc_m.predict_proba(km)[0]
        probs = {int(c): float(p) for c, p in zip(self.svc_m.classes_, mp)}
        risk = min(1.0, probs.get(1, 0) * 0.55 + probs.get(2, 0))
        confidence = float((np.max(ap) + np.max(mp)) / 2)
        elapsed = (time.perf_counter() - t0) * 1000
        return {
            "anomaly": bool(anomaly),
            "status": "ANOMALIA" if anomaly else "NORMAL",
            "maintenance_class": maint,
            "maintenance_label": MAINTENANCE_LABELS.get(maint, str(maint)),
            "failure_risk": round(risk, 4),
            "confidence": round(confidence, 4),
            "model": "Quantum Kernel SVC (4 qubits)",
            "backend": self.backend_label,
            "latency_ms": round(elapsed, 3),
            "qubits": N_QUBITS,
        }
