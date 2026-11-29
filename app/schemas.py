from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ReadingIn(BaseModel):
    """Payload a device sends. Ranges reject obviously corrupt sensor data."""
    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")
    temperature: float = Field(ge=-40, le=125)   # typical DHT22/BME280 range
    humidity: float = Field(ge=0, le=100)
    vibration: float = Field(ge=0, le=20)
    ts: Optional[datetime] = None                # server fills this if the device has no clock

    @field_validator("temperature", "humidity", "vibration")
    @classmethod
    def finite(cls, v):
        if v != v or v in (float("inf"), float("-inf")):
            raise ValueError("value must be a finite number")
        return v


class ReadingOut(BaseModel):
    id: int
    device_id: str
    ts: str
    temperature: float
    humidity: float
    vibration: float
    is_anomaly: bool
    score: Optional[float] = None
    model_ready: bool
