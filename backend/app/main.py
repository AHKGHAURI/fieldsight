"""Fasal Nigehbaan API entry point. Run: uvicorn app.main:app --reload (from backend/)."""
import logging
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .cache import DailyCache
from .geo import SQ_M_PER_ACRE, FieldGeometryError, area_m2, field_id, normalize_polygon
from .health import run_checks
from .satellite import SatelliteError, ndvi_series
from .schemas import AnalyzeRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Fasal Nigehbaan API",
    description="Satellite crop health and irrigation advisory (decision support, not an irrigation controller).",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

daily_cache = DailyCache(config.CACHE_DIR)


@app.get("/api/health")
def health():
    """Status of satellite, weather, LLM and TTS providers."""
    return run_checks()


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    """Analyse a field. M2: satellite NDVI time series (weather, water balance and advice come next)."""
    try:
        polygon = normalize_polygon(req.polygon.model_dump())
    except FieldGeometryError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    area = area_m2(polygon)
    if area / 10_000 > config.MAX_FIELD_HECTARES:
        raise HTTPException(status_code=422,
                            detail=f"Field is too large ({area / 10_000:.0f} ha); limit is {config.MAX_FIELD_HECTARES:.0f} ha")

    today = date.today()
    cache_key = f"{field_id(polygon)}_{req.days_back}_{today.isoformat()}"
    cached = daily_cache.get(cache_key)
    if cached:
        cached["cached"] = True
        return cached

    try:
        ndvi = ndvi_series(polygon, req.days_back, today=today)
    except SatelliteError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    ndvi.pop("_latest_array", None)  # used by the map overlay in M4; not JSON

    result = {
        "field_id": ndvi.pop("field_id"),
        "field": {"area_ha": round(area / 10_000, 2), "area_acres": round(area / SQ_M_PER_ACRE, 2),
                  "approx_pixels": round(area / 100)},
        "request": {"crop": req.crop, "sowing_date": req.sowing_date.isoformat() if req.sowing_date else None,
                    "soil": req.soil, "days_back": req.days_back},
        "ndvi": ndvi,
        "cached": False,
    }
    if not ndvi["timing"]["scenes_failed"]:  # don't freeze an incomplete result for the whole day
        daily_cache.put(cache_key, result)
    return result
