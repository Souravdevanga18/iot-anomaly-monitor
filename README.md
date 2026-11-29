# AI-Powered IoT Sensor Monitoring & Anomaly Detection System

An end-to-end pipeline: **ESP32 sensors -> MQTT/HTTP -> FastAPI -> SQL database -> Isolation Forest -> alerts.**

```
 ESP32 (DHT22 + vibration)            +-------------------------+
   |  HTTP POST /readings  ---------> |  FastAPI (API-key auth, |      +-----------+
   |  or MQTT iot/<id>/readings --->  |  pydantic validation)   | ---> | SQLite    |
   |                       mqtt_bridge|  ml.py: IsolationForest |      | readings  |
   +----------------------------------+-------------------------+      +-----------+
                                       GET /alerts  /stats  /readings
```

## Features
- **Ingest** over HTTP (`POST /readings`) or MQTT (`app/mqtt_bridge.py`), both using one shared pipeline (`app/service.py`).
- **Validation**: pydantic rejects out-of-range, non-numeric or badly-named payloads.
- **Security**: `X-API-Key` header (constant-time compare) on every data endpoint; the MQTT topic id overrides spoofed payload ids.
- **ML**: unsupervised Isolation Forest (scikit-learn, with StandardScaler), trained on stored normal readings via `POST /train`; every new reading is scored in real time and flagged (`is_anomaly`, `score`).
- **SQL**: indexed `readings` table, per-device `/stats` using `GROUP BY`.
- **Web dashboard** at `/` (plain HTML + canvas, no external libraries).
- **Simulator** for testing without hardware, plus **ESP32 firmware** (`firmware/esp32_sensor.ino`).
- **Tests**: `pytest` covers auth, validation, training, detection and the MQTT message handler.

## See the output (dashboard)
```bash
pip install -r requirements.txt
export IOT_API_KEY=my-secret-key        # Windows PowerShell: $env:IOT_API_KEY="my-secret-key"
uvicorn app.main:app --port 8000
```
Open **https://iot-anomaly-monitor.onrender.com/**, enter the API key, and click **Load demo data**. You get live stat cards, a chart with anomalies in red, a per-device table and the latest alerts (auto-refreshes every 3 s). Interactive API docs are at **https://iot-anomaly-monitor.onrender.com/docs** (click *Authorize* is not needed; pass the `X-API-Key` header in each request).
`/demo/seed` is for demos only; remove it before any real deployment.

## Quick start (Linux / macOS / Windows WSL)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export IOT_API_KEY=my-secret-key          # use a long random value

uvicorn app.main:app --reload --port 8000  # terminal 1  (docs at http://localhost:8000/docs)

# terminal 2: 1) send clean data  2) train  3) send data with injected faults
python simulator/simulate.py --api-key my-secret-key --n 150 --anomaly-rate 0
curl -X POST -H "X-API-Key: my-secret-key" localhost:8000/train
python simulator/simulate.py --api-key my-secret-key --n 100 --anomaly-rate 0.08
curl -H "X-API-Key: my-secret-key" localhost:8000/alerts
curl -H "X-API-Key: my-secret-key" localhost:8000/stats
```
Run tests: `pytest -q`

## Using MQTT
```bash
sudo apt install mosquitto mosquitto-clients && sudo systemctl start mosquitto
python -m app.mqtt_bridge                                 # subscribes to iot/+/readings
python simulator/simulate.py --mode mqtt --n 100          # or set USE_MQTT = true in the firmware
mosquitto_pub -t iot/sensor-09/readings -m '{"temperature":27,"humidity":50,"vibration":0.3}'
```
Mosquitto allows anonymous local connections by default; beyond a lab setup, enable username/password and TLS.

## Using real hardware
1. Wire DHT22 -> GPIO 4 and a vibration sensor's analog pin -> GPIO 34 on an ESP32.
2. Edit WiFi, server IP and API key at the top of `firmware/esp32_sensor.ino`, then flash with Arduino IDE.
3. Collect a "normal" period (e.g. an hour), call `/train`, then test by warming the sensor or tapping the vibration sensor.

## API
| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | no | liveness + whether a model is loaded |
| POST | `/readings` | key | ingest + score one reading |
| GET | `/readings` | key | recent readings (`device_id`, `limit`) |
| GET | `/alerts` | key | only anomalous readings |
| GET | `/stats` | key | per-device counts and averages |
| POST | `/train` | key | (re)train on stored normal data (`contamination`) |

## Design notes (interview talking points)
- **Why Isolation Forest?** Faults are rare and unlabelled; it needs no labels and scoring is cheap per message.
- **`contamination`** sets the expected anomaly share: higher flags more readings (more false alarms), lower flags fewer (more misses). In a simulated run it flagged 12 of 14 injected faults.
- **Next steps**: PostgreSQL/TimescaleDB for scale; HTTPS + per-device keys or MQTT TLS; scheduled retraining and drift monitoring; Docker; Grafana dashboard.
- Train while the system is behaving normally, or the model will learn faults as normal.
