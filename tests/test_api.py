import os
import random
import tempfile

import pytest
from fastapi.testclient import TestClient

tmp = tempfile.mkdtemp()
os.environ["IOT_DB_PATH"] = os.path.join(tmp, "t.db")
os.environ["IOT_MODEL_PATH"] = os.path.join(tmp, "m.joblib")
os.environ["IOT_API_KEY"] = "test-key"

from app.main import app  # noqa: E402
from app.mqtt_bridge import handle_message  # noqa: E402

H = {"X-API-Key": "test-key"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def good(**kw):
    d = {"device_id": "dev-1", "temperature": 26.0, "humidity": 55.0, "vibration": 0.3}
    d.update(kw)
    return d


def test_auth_required(client):
    assert client.post("/readings", json=good()).status_code == 401
    assert client.post("/readings", json=good(), headers={"X-API-Key": "nope"}).status_code == 401
    assert client.get("/alerts").status_code == 401


def test_validation(client):
    for bad in [good(temperature=999), good(humidity=-5), good(vibration=100),
                good(device_id="bad id!"), {"device_id": "x"}]:
        assert client.post("/readings", json=bad, headers=H).status_code == 422


def test_store_and_no_model_yet(client):
    r = client.post("/readings", json=good(), headers=H)
    assert r.status_code == 201
    assert r.json()["model_ready"] is False and r.json()["is_anomaly"] is False
    assert client.post("/train", headers=H).status_code == 409   # not enough data


def test_train_and_detect(client):
    random.seed(1)
    for _ in range(200):
        client.post("/readings", headers=H, json=good(
            temperature=round(random.gauss(26, 0.8), 2),
            humidity=round(random.gauss(55, 2), 2),
            vibration=round(abs(random.gauss(0.3, 0.05)), 3)))
    assert client.post("/train", headers=H).status_code == 200
    assert client.get("/health").json()["model_ready"] is True

    normal = client.post("/readings", headers=H, json=good()).json()
    assert normal["is_anomaly"] is False
    fault = client.post("/readings", headers=H, json=good(temperature=70, vibration=3.5)).json()
    assert fault["is_anomaly"] is True and fault["score"] < 0

    alerts = client.get("/alerts", headers=H).json()
    assert any(a["id"] == fault["id"] for a in alerts)
    assert client.get("/stats", headers=H).json()[0]["anomalies"] >= 1


def test_mqtt_handler(client):
    ok = handle_message("iot/dev-mqtt/readings",
                        b'{"temperature": 26, "humidity": 55, "vibration": 0.3}')
    assert ok and ok["device_id"] == "dev-mqtt"
    spoof = handle_message("iot/dev-mqtt/readings",
                           b'{"device_id": "admin", "temperature": 26, "humidity": 55, "vibration": 0.3}')
    assert spoof["device_id"] == "dev-mqtt"
    assert handle_message("iot/dev-mqtt/readings", b"not json") is None
    assert handle_message("iot/dev-mqtt/readings", b'{"temperature": 999, "humidity": 5, "vibration": 1}') is None


def test_dashboard_and_demo(client):
    r = client.get("/")
    assert r.status_code == 200 and "IoT Sensor Monitoring" in r.text
    assert client.post("/demo/seed").status_code == 401
    out = client.post("/demo/seed", headers=H).json()
    assert out["injected_faults"] > 0 and out["flagged"] > 0
