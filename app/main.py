import logging
from contextlib import asynccontextmanager
from typing import Optional

import os

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from . import db, demo, ml, service
from .schemas import ReadingIn, ReadingOut
from .security import require_api_key

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("iot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="IoT Sensor Monitoring & Anomaly Detection", version="1.0.0", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "model_ready": ml.is_ready()}


@app.post("/readings", response_model=ReadingOut, status_code=201, dependencies=[Depends(require_api_key)])
def post_reading(reading: ReadingIn):
    out = service.ingest(reading)
    if out["is_anomaly"]:
        log.warning("ANOMALY device=%s temp=%.1f hum=%.1f vib=%.2f score=%s",
                    out["device_id"], out["temperature"], out["humidity"], out["vibration"], out["score"])
    return out


@app.get("/readings", dependencies=[Depends(require_api_key)])
def get_readings(device_id: Optional[str] = None, limit: int = Query(100, ge=1, le=1000)):
    return db.list_readings(device_id=device_id, limit=limit)


@app.get("/alerts", dependencies=[Depends(require_api_key)])
def get_alerts(device_id: Optional[str] = None, limit: int = Query(50, ge=1, le=1000)):
    return db.list_readings(device_id=device_id, only_anomalies=True, limit=limit)


@app.get("/stats", dependencies=[Depends(require_api_key)])
def get_stats():
    return db.stats()


@app.post("/train", dependencies=[Depends(require_api_key)])
def train(contamination: float = Query(0.02, gt=0, lt=0.5)):
    try:
        return ml.train(contamination)
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))


@app.post("/demo/seed", dependencies=[Depends(require_api_key)])
def demo_seed():
    """Fill the DB with simulated data, train, and inject faults (for demos only)."""
    return demo.seed()
