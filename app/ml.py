"""Isolation Forest anomaly detector.

Isolation Forest isolates points with random splits; anomalies need fewer splits,
so they get lower scores. It is unsupervised, which suits sensor data where we
rarely have labelled faults.
"""
import os
import threading

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config, db

_lock = threading.Lock()
_model = None


def _load():
    global _model
    if _model is None and os.path.exists(config.MODEL_PATH):
        _model = joblib.load(config.MODEL_PATH)
    return _model


def reset():
    global _model
    _model = None


def is_ready() -> bool:
    return _load() is not None


def train(contamination: float = 0.02) -> dict:
    rows = db.training_rows()
    if len(rows) < config.MIN_TRAIN_ROWS:
        raise ValueError(f"Need at least {config.MIN_TRAIN_ROWS} normal readings, have {len(rows)}")
    X = np.array([[r[f] for f in config.FEATURES] for r in rows])
    pipe = make_pipeline(
        StandardScaler(),
        IsolationForest(n_estimators=200, contamination=contamination, random_state=42),
    )
    pipe.fit(X)
    os.makedirs(os.path.dirname(config.MODEL_PATH) or ".", exist_ok=True)
    joblib.dump(pipe, config.MODEL_PATH)
    global _model
    with _lock:
        _model = pipe
    return {"trained_on": len(rows), "contamination": contamination}


def score(temperature: float, humidity: float, vibration: float):
    """Return (is_anomaly, score). Score < 0 means more abnormal."""
    model = _load()
    if model is None:
        return False, None
    X = np.array([[temperature, humidity, vibration]])
    s = float(model.decision_function(X)[0])
    pred = int(model.predict(X)[0])  # -1 = anomaly
    return pred == -1, round(s, 4)
