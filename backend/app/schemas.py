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


class AnalyzeRequest(BaseModel):
    polygon: PolygonIn
    crop: Crop | None = None
    sowing_date: date | None = None
    soil: Soil = "loam"
    language: Literal["ur", "roman_ur", "en"] = "ur"
    days_back: int = Field(config.S2_DEFAULT_DAYS_BACK, ge=10, le=365)
