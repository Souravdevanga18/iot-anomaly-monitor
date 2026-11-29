"""SQLite storage layer (plain SQL, no ORM, so the queries are easy to explain)."""
import os
import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id   TEXT    NOT NULL,
    ts          TEXT    NOT NULL,          -- ISO-8601 UTC timestamp
    temperature REAL    NOT NULL,          -- degrees C
    humidity    REAL    NOT NULL,          -- % relative humidity
    vibration   REAL    NOT NULL,          -- g (RMS)
    is_anomaly  INTEGER NOT NULL DEFAULT 0,
    score       REAL                       -- IsolationForest decision score
);
CREATE INDEX IF NOT EXISTS idx_readings_device_ts ON readings(device_id, ts);
CREATE INDEX IF NOT EXISTS idx_readings_anomaly   ON readings(is_anomaly);
"""


@contextmanager
def get_conn():
    path = config.DB_PATH
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as c:
        c.executescript(SCHEMA)


def insert_reading(device_id, ts, temperature, humidity, vibration, is_anomaly, score):
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO readings (device_id, ts, temperature, humidity, vibration, is_anomaly, score) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (device_id, ts, temperature, humidity, vibration, int(is_anomaly), score),
        )
        return cur.lastrowid


def list_readings(device_id=None, only_anomalies=False, limit=100):
    q, args = "SELECT * FROM readings WHERE 1=1", []
    if device_id:
        q += " AND device_id = ?"
        args.append(device_id)
    if only_anomalies:
        q += " AND is_anomaly = 1"
    q += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    with get_conn() as c:
        return [dict(r) for r in c.execute(q, args).fetchall()]


def training_rows(limit=50000):
    """Rows not flagged as anomalies, used as 'normal' training data."""
    with get_conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT temperature, humidity, vibration FROM readings "
            "WHERE is_anomaly = 0 ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]


def stats():
    with get_conn() as c:
        rows = c.execute(
            "SELECT device_id, COUNT(*) AS readings, SUM(is_anomaly) AS anomalies, "
            "ROUND(AVG(temperature),2) AS avg_temp, ROUND(AVG(humidity),2) AS avg_hum, "
            "ROUND(AVG(vibration),3) AS avg_vib, MAX(ts) AS last_seen "
            "FROM readings GROUP BY device_id ORDER BY device_id").fetchall()
        return [dict(r) for r in rows]
