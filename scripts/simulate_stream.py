from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import time, requests, pandas as pd

API="http://127.0.0.1:8000/predict"
DATA=Path(__file__).resolve().parents[1]/"data"/"forzy_sensor_data.csv"
df=pd.read_csv(DATA)
for _,r in df.tail(30).iterrows():
    payload={
      "asset_id":"MOTOR-001","tensao_V":float(r.tensao_V),"corrente_A":float(r.corrente_A),
      "temperatura_C":float(r.temperatura_C),"rotacao_RPM":float(r.rotacao_RPM),
      "vibracao_mm_s":float(r.vibracao_mm_s),"pressao_bar":float(r.pressao_bar),
      "eficiencia_pct":float(r.eficiencia_pct),"harmonicos_thd":float(r.harmonicos_thd),
      "corrente_partida_A":float(r.corrente_partida_A),"model_mode":"classical"
    }
    try:
      x=requests.post(API,json=payload,timeout=20).json()
      print(x["timestamp"], x["primary"]["status"], f"risco={x['primary']['failure_risk']:.2f}")
    except Exception as e: print("Erro:",e)
    time.sleep(1)
