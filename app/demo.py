"""One-click demo data: clean readings -> train -> readings with injected faults."""
import math
import random

from . import ml, service
from .schemas import ReadingIn


def _normal(i):
    return (26 + 3 * math.sin(i / 20) + random.gauss(0, 0.4),
            55 - 4 * math.sin(i / 20) + random.gauss(0, 1.2),
            abs(random.gauss(0.30, 0.05)))


def _fault(i):
    t, h, v = _normal(i)
    kind = random.choice(["overheat", "bearing", "leak"])
    if kind == "overheat":
        t += random.uniform(15, 30)
    elif kind == "bearing":
        v += random.uniform(1.5, 4.0)
        t += random.uniform(3, 8)
    else:
        h += random.uniform(25, 40)
    return min(t, 120), min(h, 100), min(v, 19)


def _send(dev, vals):
    t, h, v = vals
    return service.ingest(ReadingIn(device_id=dev, temperature=round(t, 2),
                                    humidity=round(h, 2), vibration=round(v, 3)))


def seed(clean=150, live=80, fault_rate=0.1, devices=2):
    for i in range(clean):
        for d in range(1, devices + 1):
            _send(f"sensor-{d:02d}", _normal(i))
    info = ml.train()
    injected = flagged = 0
    for i in range(live):
        for d in range(1, devices + 1):
            bad = random.random() < fault_rate
            out = _send(f"sensor-{d:02d}", (_fault if bad else _normal)(i + clean))
            injected += bad
            flagged += out["is_anomaly"]
    return {**info, "live_readings": live * devices, "injected_faults": injected, "flagged": flagged}
