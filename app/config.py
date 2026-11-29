import os

API_KEY = os.getenv("IOT_API_KEY", "dev-key-change-me")
DB_PATH = os.getenv("IOT_DB_PATH", "data/iot.db")
MODEL_PATH = os.getenv("IOT_MODEL_PATH", "data/model.joblib")
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/+/readings")

FEATURES = ["temperature", "humidity", "vibration"]
MIN_TRAIN_ROWS = 50
