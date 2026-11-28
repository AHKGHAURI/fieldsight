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
    use_llm: bool = Field(True, description="False: template advice only (fast); fetch LLM wording via /api/advice")
    as_of_date: date | None = Field(
        None, description="Analyse as if it were this date (Season Replay). Defaults to today.")


class ReplayRequest(BaseModel):
    """Season Replay: compare the app's advice with a fixed habit schedule over a season."""
    polygon: PolygonIn
    crop: Crop
    sowing_date: date
    soil: Soil = "loam"
    end_date: date | None = Field(None, description="Last day to replay (default: today, or the season's end)")
    every_days: int | None = Field(None, ge=5, le=30, description="Habit schedule: irrigate every N days (default: typical for the crop)")
    depth_mm: float = Field(75, ge=25, le=150, description="Water applied per irrigation (typical flood: 75 mm)")


class SignUpRequest(BaseModel):
    name: str = Field(..., max_length=80)
    identifier: str = Field(..., max_length=120, description="Phone number or email")
    password: str = Field(..., max_length=200)


class LogInRequest(BaseModel):
    identifier: str = Field(..., max_length=120)
    password: str = Field(..., max_length=200)


class ResetRequest(BaseModel):
    identifier: str = Field(..., max_length=120)
    code: str = Field(..., max_length=40, description="Recovery code shown at sign-up")
    password: str = Field(..., max_length=200)


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=config.TTS_MAX_CHARS)
    lang: Literal["ur", "en"] = "ur"
    sig: str | None = Field(None, max_length=64, description="Signature from the advice (advice[lang].sig)")


class Reason(BaseModel, extra="allow"):
    code: str


class AdviceRequest(BaseModel):
    """Facts as returned by /api/analyze; only the fields the wording needs are used."""
    crop: Crop | None = None
    days_after_sowing: int | None = None
    status: Literal["green", "yellow", "red"]
    confidence: Literal["high", "medium", "low"]
    action: str | None = None
    reasons: list[Reason] = Field(..., max_length=20)