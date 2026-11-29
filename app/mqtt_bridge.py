"""Subscribes to MQTT topic iot/<device_id>/readings and feeds the same ingest
pipeline as the HTTP API. Run:  python -m app.mqtt_bridge
"""
import json
import logging

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from . import config, db, service
from .schemas import ReadingIn

log = logging.getLogger("mqtt-bridge")


def handle_message(topic: str, payload: bytes):
    """Parse + validate + store one message. Returns the stored dict or None."""
    try:
        data = json.loads(payload)
        # the device id in the topic wins over anything in the payload (prevents spoofing)
        parts = topic.split("/")
        if len(parts) == 3:
            data["device_id"] = parts[1]
        reading = ReadingIn(**data)
    except (json.JSONDecodeError, ValidationError, TypeError) as e:
        log.warning("Rejected message on %s: %s", topic, str(e)[:120])
        return None
    out = service.ingest(reading)
    if out["is_anomaly"]:
        log.warning("ANOMALY device=%s %s", out["device_id"], out)
    return out


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    db.init_db()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def on_connect(c, userdata, flags, reason_code, properties=None):
        log.info("Connected to broker (%s), subscribing to %s", reason_code, config.MQTT_TOPIC)
        c.subscribe(config.MQTT_TOPIC)

    client.on_connect = on_connect
    client.on_message = lambda c, u, m: handle_message(m.topic, m.payload)
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=60)
    client.loop_forever()


if __name__ == "__main__":
    main()
