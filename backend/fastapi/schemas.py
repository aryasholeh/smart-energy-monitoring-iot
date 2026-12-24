
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class EnergyReadingCreate(BaseModel):
    device_id: str

    voltage: Optional[float] = None
    current: Optional[float] = None
    power: Optional[float] = None
    energy: Optional[float] = None
    frequency: Optional[float] = None
    power_factor: Optional[float] = None


class EnergyReadingResponse(BaseModel):
    id: int
    device_id: str

    voltage: Optional[float] = None
    current: Optional[float] = None
    power: Optional[float] = None
    energy: Optional[float] = None
    frequency: Optional[float] = None
    power_factor: Optional[float] = None

    recorded_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)