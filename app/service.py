"""Shared ingest logic used by both the HTTP API and the MQTT bridge."""
from datetime import datetime, timezone

from . import db, ml
from .schemas import ReadingIn


def ingest(reading: ReadingIn) -> dict:
    ts = reading.ts or datetime.now(timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    ts_iso = ts.astimezone(timezone.utc).isoformat(timespec="seconds")
    anomaly, score = ml.score(reading.temperature, reading.humidity, reading.vibration)
    rid = db.insert_reading(reading.device_id, ts_iso, reading.temperature,
                            reading.humidity, reading.vibration, anomaly, score)
    return {
        "id": rid, "device_id": reading.device_id, "ts": ts_iso,
        "temperature": reading.temperature, "humidity": reading.humidity,
        "vibration": reading.vibration, "is_anomaly": anomaly, "score": score,
        "model_ready": ml.is_ready(),
    }
