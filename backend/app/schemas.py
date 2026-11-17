"""Request models for the API."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from . import config

Crop = Literal["wheat", "rice", "cotton", "sugarcane", "maize"]
Soil = Literal["sandy", "loam", "clay"]


class PolygonIn(BaseModel):
    type: Literal["Polygon"]
    coordinates: list[list[list[float]]] = Field(..., description="[[[lon, lat], ...]] (GeoJSON order)")


class IrrigationEvent(BaseModel):
    date: date
    depth_mm: float | None = Field(None, ge=0, le=300,
                                   description="Applied depth; omit if unknown (bucket is treated as refilled)")


class AnalyzeRequest(BaseModel):
    polygon: PolygonIn
    crop: Crop | None = None
    sowing_date: date | None = None
    soil: Soil = "loam"
    language: Literal["ur", "roman_ur", "en"] = "ur"
    days_back: int = Field(config.S2_DEFAULT_DAYS_BACK, ge=10, le=365)
    irrigations: list[IrrigationEvent] = Field(default_factory=list, max_length=100)
