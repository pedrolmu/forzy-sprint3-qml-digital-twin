from __future__ import annotations
import json, sqlite3
from datetime import datetime, timezone
from app.core.config import DB_PATH

DDL = """
CREATE TABLE IF NOT EXISTS sensor_readings (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 timestamp TEXT NOT NULL,
 asset_id TEXT NOT NULL,
 payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS predictions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 timestamp TEXT NOT NULL,
 asset_id TEXT NOT NULL,
 requested_mode TEXT NOT NULL,
 model TEXT NOT NULL,
 backend TEXT NOT NULL,
 status TEXT NOT NULL,
 maintenance_label TEXT NOT NULL,
 failure_risk REAL NOT NULL,
 confidence REAL NOT NULL,
 latency_ms REAL NOT NULL,
 result_json TEXT NOT NULL
);
"""

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as c:
        c.executescript(DDL)

def save_prediction(asset_id, requested_mode, payload, result):
    init_db()
    ts = datetime.now(timezone.utc).isoformat()
    primary = result["primary"]
    with connect() as c:
        c.execute("INSERT INTO sensor_readings(timestamp,asset_id,payload_json) VALUES(?,?,?)",
                  (ts,asset_id,json.dumps(payload,ensure_ascii=False)))
        c.execute("""INSERT INTO predictions(timestamp,asset_id,requested_mode,model,backend,status,
                     maintenance_label,failure_risk,confidence,latency_ms,result_json)
                     VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                  (ts,asset_id,requested_mode,primary["model"],primary["backend"],primary["status"],
                   primary["maintenance_label"],primary["failure_risk"],primary["confidence"],
                   primary["latency_ms"],json.dumps(result,ensure_ascii=False)))
    return ts

def history(limit=100, asset_id=None):
    init_db()
    sql = "SELECT * FROM predictions"
    args=[]
    if asset_id:
        sql += " WHERE asset_id=?"; args.append(asset_id)
    sql += " ORDER BY id DESC LIMIT ?"; args.append(limit)
    with connect() as c:
        return [dict(r) for r in c.execute(sql,args).fetchall()]
