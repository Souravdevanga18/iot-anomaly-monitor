# AI-Powered IoT Sensor Monitoring & Anomaly Detection System

An end-to-end IoT monitoring and anomaly detection pipeline:

**ESP32 Sensors → MQTT/HTTP → FastAPI → SQL Database → Isolation Forest → Alerts**

## Live Demo

**Live Dashboard:** https://iot-anomaly-monitor.onrender.com/

**API Documentation:** https://iot-anomaly-monitor.onrender.com/docs

Open the live dashboard, enter your API key if prompted, and click **Load Demo Data** to explore sensor readings, anomaly detection, device statistics, and alerts.

> Note: The Render free service may sleep after inactivity. The first request can take some time to respond.

## System Architecture

```text
ESP32 Sensors (DHT22 + Vibration)
          |
       HTTP / MQTT
          |
       FastAPI
          |
    Data Validation
          |
      SQLite DB
          |
   StandardScaler
          |
    Isolation Forest
          |
   Anomaly Detection
          |
    Alerts + Dashboard
```

## Features

- **Data Ingestion:** Supports HTTP (`POST /readings`) and MQTT using a shared processing pipeline.
- **Data Validation:** Pydantic validates sensor payloads and rejects invalid values.
- **Security:** API-key authentication using the `X-API-Key` header.
- **Machine Learning:** Unsupervised anomaly detection using Isolation Forest with StandardScaler.
- **SQL Database:** SQLite storage with indexed sensor readings and per-device statistics.
- **Real-Time Scoring:** Incoming readings are evaluated and flagged as normal or anomalous.
- **Web Dashboard:** Displays sensor statistics, anomaly charts, device information, and latest alerts.
- **Simulator:** Generates sensor readings without physical hardware.
- **ESP32 Firmware:** Supports real sensor integration.
- **Testing:** Pytest covers authentication, validation, model training, anomaly detection, and MQTT handling.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | FastAPI |
| Machine Learning | Scikit-learn |
| Algorithm | Isolation Forest |
| Data Preprocessing | StandardScaler |
| Database | SQLite |
| Data Validation | Pydantic |
| IoT Hardware | ESP32, DHT22, Vibration Sensor |
| Communication | HTTP, MQTT |
| Testing | Pytest |
| Frontend | HTML, CSS, JavaScript |

## Quick Start (Windows PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/Souravdevanga18/iot-anomaly-monitor.git
cd iot-anomaly-monitor
```

### 2. Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Set the API key

```powershell
$env:IOT_API_KEY="my-secret-key"
```

Use a strong, private key for your own deployment.

### 5. Start the application

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Open the local dashboard at:

http://localhost:8000/

API documentation:

http://localhost:8000/docs

## API Endpoints

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| GET | `/health` | No | Application health |
| POST | `/readings` | API Key | Submit sensor readings |
| GET | `/readings` | API Key | Retrieve readings |
| GET | `/alerts` | API Key | Retrieve anomaly alerts |
| GET | `/stats` | API Key | Device statistics |
| POST | `/train` | API Key | Train the ML model |

## Machine Learning Approach

The project uses **Isolation Forest**, an unsupervised machine learning algorithm.

### Input Features

- Temperature
- Humidity
- Vibration

### Workflow

1. Collect sensor readings.
2. Store readings in the database.
3. Train the Isolation Forest model using normal readings.
4. Evaluate incoming sensor readings.
5. Identify unusual patterns.
6. Generate anomaly alerts.

The model uses `StandardScaler` for feature scaling and Isolation Forest for anomaly detection.

## Using the Simulator

The simulator allows testing without physical sensors.

Example:

```powershell
python simulator/simulate.py --api-key my-secret-key --n 150 --anomaly-rate 0
```

Train the model:

```powershell
curl.exe -X POST -H "X-API-Key: my-secret-key" http://localhost:8000/train
```

Generate readings with injected anomalies:

```powershell
python simulator/simulate.py --api-key my-secret-key --n 100 --anomaly-rate 0.08
```

Run tests:

```powershell
pytest -q
```

## Using MQTT

The project supports MQTT communication through `app/mqtt_bridge.py`.

The bridge subscribes to:

```text
iot/+/readings
```

Example MQTT payload:

```json
{
  "temperature": 27,
  "humidity": 50,
  "vibration": 0.3
}
```

For production deployments, configure MQTT authentication and TLS.

## Using Real Hardware

1. Connect the DHT22 sensor to GPIO 4 on the ESP32.
2. Connect the vibration sensor's analog output to GPIO 34.
3. Configure Wi-Fi credentials, server address, and API key in the firmware.
4. Upload the firmware using Arduino IDE.
5. Collect normal sensor readings and train the model.
6. Test the system using unusual sensor conditions.

Never publish actual Wi-Fi credentials or API keys in the repository.

## Future Enhancements

- PostgreSQL or TimescaleDB integration.
- Secure MQTT communication using TLS.
- Per-device API keys.
- Automated model retraining.
- Model drift monitoring.
- Docker-based deployment.
- Grafana integration.

## Interview Talking Points

**Why Isolation Forest?**

Sensor faults are often rare and labelled fault data may not be available. Isolation Forest can identify unusual patterns without requiring labelled training data.

**What is contamination?**

The contamination parameter controls the expected proportion of anomalies used by the Isolation Forest model to determine its decision threshold.

**Why StandardScaler?**

It standardizes input features so temperature, humidity, and vibration are represented on comparable scales.

## Run Tests

```powershell
pytest -q
```

## Author

**Sourav Devanga**

GitHub: https://github.com/Souravdevanga18
