"""Simulates one or more IoT devices (use this when you don't have hardware yet).

  python simulator/simulate.py --mode http --n 300 --anomaly-rate 0     # collect clean training data
  python simulator/simulate.py --mode http --n 100 --anomaly-rate 0.08  # live run with injected faults
  python simulator/simulate.py --mode mqtt --n 100                      # via a broker
"""
import argparse
import json
import math
import os
import random
import time

import requests


def normal_reading(i):
    # slow temperature wave + noise; humidity inversely related; low vibration
    temp = 26 + 3 * math.sin(i / 20) + random.gauss(0, 0.4)
    hum = 55 - 4 * math.sin(i / 20) + random.gauss(0, 1.2)
    vib = abs(random.gauss(0.30, 0.05))
    return temp, hum, vib


def faulty_reading(i):
    kind = random.choice(["overheat", "bearing", "leak"])
    temp, hum, vib = normal_reading(i)
    if kind == "overheat":
        temp += random.uniform(15, 30)
    elif kind == "bearing":
        vib += random.uniform(1.5, 4.0)
        temp += random.uniform(3, 8)
    else:
        hum += random.uniform(25, 40)
    return min(temp, 120), min(hum, 100), min(vib, 19)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["http", "mqtt"], default="http")
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--api-key", default=os.getenv("IOT_API_KEY", "dev-key-change-me"))
    p.add_argument("--devices", type=int, default=2)
    p.add_argument("--n", type=int, default=100, help="readings per device")
    p.add_argument("--interval", type=float, default=0.0, help="seconds between readings")
    p.add_argument("--anomaly-rate", type=float, default=0.05)
    p.add_argument("--mqtt-host", default="localhost")
    p.add_argument("--mqtt-port", type=int, default=1883)
    a = p.parse_args()

    client = None
    if a.mode == "mqtt":
        import paho.mqtt.client as mqtt
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.connect(a.mqtt_host, a.mqtt_port)
        client.loop_start()

    flagged = sent = injected = 0
    for i in range(a.n):
        for d in range(1, a.devices + 1):
            dev = f"sensor-{d:02d}"
            bad = random.random() < a.anomaly_rate
            injected += bad
            t, h, v = (faulty_reading if bad else normal_reading)(i)
            payload = {"device_id": dev, "temperature": round(t, 2),
                       "humidity": round(h, 2), "vibration": round(v, 3)}
            if a.mode == "http":
                r = requests.post(f"{a.url}/readings", json=payload,
                                  headers={"X-API-Key": a.api_key}, timeout=5)
                r.raise_for_status()
                flagged += r.json()["is_anomaly"]
            else:
                client.publish(f"iot/{dev}/readings", json.dumps(payload))
            sent += 1
        if a.interval:
            time.sleep(a.interval)
    print(f"sent={sent} injected_faults={injected}" + (f" flagged_by_model={flagged}" if a.mode == "http" else ""))
    if client:
        client.loop_stop()


if __name__ == "__main__":
    main()
