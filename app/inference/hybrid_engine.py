from __future__ import annotations
import threading
from app.inference.classical_engine import ClassicalEngine
from app.inference.data_pipeline import single_reading_features

class HybridEngine:
    def __init__(self):
        self.classical = ClassicalEngine()
        self._quantum = None
        self._quantum_lock = threading.Lock()

    def quantum(self):
        if self._quantum is None:
            with self._quantum_lock:
                if self._quantum is None:
                    from app.inference.quantum_engine import QuantumEngine
                    self._quantum = QuantumEngine()
        return self._quantum

    def predict(self, payload: dict):
        features = single_reading_features(payload)
        mode = payload.get("model_mode", "classical")
        c = self.classical.predict(features)
        if mode == "classical":
            return {"primary": c, "classical": c, "quantum": None, "agreement": None, "note": None}
        from app.inference.quantum_engine import QuantumUnavailable
        try:
            q = self.quantum().predict(features)
        except QuantumUnavailable as exc:
            return {
                "primary": c, "classical": c, "quantum": None, "agreement": None,
                "note": f"QML indisponível; fallback clássico aplicado. {exc}",
            }
        agreement = c["status"] == q["status"] and c["maintenance_class"] == q["maintenance_class"]
        q_is_fallback = "NÃO é Qiskit" in q["backend"]
        backend_note = None
        if q_is_fallback:
            backend_note = (
                "Qiskit/Aer não está instalado neste ambiente; o motor quântico está usando um fallback local "
                "explicitamente identificado. Para a evidência final da disciplina, execute com Qiskit/Aer instalado."
            )
        if mode == "quantum":
            return {"primary": q, "classical": c, "quantum": q, "agreement": agreement, "note": backend_note}
        note = "Modo compare: clássico é primário por latência operacional; QML atua como segunda opinião experimental."
        if backend_note:
            note += " " + backend_note
        return {"primary": c, "classical": c, "quantum": q, "agreement": agreement, "note": note}
