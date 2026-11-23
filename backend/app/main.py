"""Fasal Nigehbaan API entry point. Run: uvicorn app.main:app --reload (from backend/)."""
import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .cache import AdviceCache, DailyCache, SceneCache
from .clock import today_pk
from .advisor import build_all
from .llm import build_advice_llm
from .llm import providers as llm_providers
from .overlay import render_png, to_lonlat
from .rules import evaluate
from .zones import analyze_zones
from .geo import SQ_M_PER_ACRE, FieldGeometryError, area_m2, field_id, normalize_polygon
from .health import run_checks
from .ratelimit import limit
from .signing import sign_advice, verify
from .satellite import SatelliteError, ndvi_series
from .schemas import AdviceRequest, AnalyzeRequest, TTSRequest
from .tts import TTSError, synthesize
from .tts import available as tts_available
from .water import weather_and_balance
from .waterbalance import WaterBalanceError
from .weather import WeatherError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)

app = FastAPI(
    title="Fasal Nigehbaan API",
    description="Satellite crop health and irrigation advisory (decision support, not an irrigation controller).",
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

daily_cache = DailyCache(config.CACHE_DIR)
scene_cache = SceneCache(config.CACHE_DIR)
advice_cache = AdviceCache(config.CACHE_DIR, ttl_s=24 * 3600)
MAX_SEASON_AGE_DAYS = 400


@app.get("/api/health")
def health():
    """Status of satellite, weather, LLM and TTS providers."""
    return run_checks()


@app.get("/api/ndvi-image")
def ndvi_image(field_id: str = Query(..., pattern=r"^[0-9a-f]{16}$"),
               day: date = Query(..., alias="date"),
               mode: Literal["ndvi", "zones"] = "ndvi"):
    """Transparent PNG of a field's NDVI (or zones) on a date; bounds in the X-Bounds header (W,S,E,N).

    Only works for fields and dates already analysed (pixels come from the scene cache).
    """
    hit = scene_cache.find_by_date(field_id, day.isoformat())
    if hit is None:
        raise HTTPException(status_code=404, detail="No clear image cached for this field and date; analyse first")
    meta, arr = hit
    png, bounds = render_png(arr, meta["crs"], meta["transform"], mode=mode)
    return Response(content=png, media_type="image/png",
                    headers={"X-Bounds": ",".join(map(str, bounds)), "Cache-Control": "public, max-age=86400",
                             "Access-Control-Expose-Headers": "X-Bounds"})


@app.post("/api/tts", dependencies=[Depends(limit("tts"))])
def tts(req: TTSRequest):
    """Speak advice text (Urdu or English) as WAV audio. Cached: the same text is only synthesised once.
    Only advice written by this server is spoken: `sig` must be the signature sent with that advice."""
    if config.TTS_REQUIRE_SIGNATURE and not verify(req.text, req.lang, req.sig):
        raise HTTPException(status_code=403, detail="Voice is only available for advice from this app")
    if not tts_available():
        raise HTTPException(status_code=503, detail="No text-to-speech provider configured")
    try:
        wav, model, cached = synthesize(req.text, req.lang)
    except TTSError as exc:
        raise HTTPException(status_code=503, detail=f"Voice not available right now: {exc}") from exc
    return Response(content=wav, media_type="audio/wav",
                    headers={"X-TTS-Model": model, "X-TTS-Cached": str(cached).lower(),
                             "Cache-Control": "private, max-age=86400",
                             "Access-Control-Expose-Headers": "X-TTS-Model, X-TTS-Cached"})


@app.post("/api/advice", dependencies=[Depends(limit("advice"))])
def advice(req: AdviceRequest):
    """Reword already-computed facts with the LLM (checked; template fallback). Lets the app show the
    template advice instantly and swap in the LLM wording when it arrives. Cached per facts for a day,
    so 'I irrigated' / dashboard revisits with the same input don't re-hit the LLM."""
    facts = req.model_dump()
    facts["reasons"] = [r.model_dump() for r in req.reasons]
    cache_key = hashlib.sha1(req.model_dump_json().encode()).hexdigest()[:16]
    cached = advice_cache.get(cache_key)
    if cached is not None:
        return sign_advice(cached)
    try:
        result = build_advice_llm(facts) if llm_providers() else build_all(facts)
    except (KeyError, ValueError, TypeError) as exc:  # unknown reason code / malformed parameters
        raise HTTPException(status_code=422, detail=f"Invalid facts: {exc}") from exc
    advice_cache.put(cache_key, result)
    return sign_advice(result)


@app.post("/api/analyze", dependencies=[Depends(limit("analyze"))])
def analyze(req: AnalyzeRequest):
    """Analyse a field: satellite NDVI + zones + weather + water balance -> status, confidence and advice.

    Set `as_of_date` to a past date to replay a season (Season Replay): every sub-engine uses it as "today".
    """
    try:
        polygon = normalize_polygon(req.polygon.model_dump())
    except FieldGeometryError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    area = area_m2(polygon)
    if area / 10_000 > config.MAX_FIELD_HECTARES:
        raise HTTPException(status_code=422,
                            detail=f"Field is too large ({area / 10_000:.0f} ha); limit is {config.MAX_FIELD_HECTARES:.0f} ha")

    real_today = today_pk()
    if req.as_of_date and req.as_of_date > real_today:
        raise HTTPException(status_code=422, detail="as_of_date is in the future")
    if req.as_of_date and req.as_of_date < real_today - timedelta(days=MAX_SEASON_AGE_DAYS):
        raise HTTPException(status_code=422, detail="as_of_date is more than a year ago")
    today = req.as_of_date or real_today
    if req.sowing_date and req.sowing_date > today:
        raise HTTPException(status_code=422, detail="Sowing date is after as_of_date / today")
    if req.sowing_date and req.sowing_date < today - timedelta(days=MAX_SEASON_AGE_DAYS):
        raise HTTPException(status_code=422, detail="Sowing date is more than a year before the analysis date")

    # For a replay, extend the satellite window to at least reach sowing (NDVI before sowing is irrelevant)
    days_back = req.days_back
    if req.sowing_date:
        needed = (today - req.sowing_date).days + 7  # small buffer
        if needed > days_back:
            days_back = min(needed, 365)

    # Same field + same inputs + same day -> stored result (every input is part of the key)
    fid = field_id(polygon)
    req_hash = hashlib.sha1(req.model_dump_json(exclude={"polygon"}).encode()).hexdigest()[:10]
    cache_key = f"{fid}_{req_hash}_{today.isoformat()}"
    cached = daily_cache.get(cache_key)
    if cached:
        cached["cached"] = True
        cached["advice"] = sign_advice(cached["advice"])
        return cached

    irrigations = [{"date": e.date.isoformat(), "depth_mm": e.depth_mm} for e in req.irrigations]
    errors = {}
    with ThreadPoolExecutor(max_workers=2) as ex:
        sat_future = ex.submit(ndvi_series, polygon, days_back, today)
        water_future = ex.submit(weather_and_balance, polygon, today, req.crop, req.sowing_date,
                                 req.soil, irrigations)
        zones = None
        try:
            ndvi = sat_future.result()
            latest_arr, latest_meta = ndvi.pop("_latest_array", None), ndvi.pop("_latest_meta", None)
            ndvi.pop("field_id", None)
            zones = analyze_zones(latest_arr)
            if latest_arr is not None:
                _, bounds = to_lonlat(latest_arr, latest_meta["crs"], latest_meta["transform"])
                day = latest_meta["date"]
                zones["overlay"] = {
                    "date": day, "bounds": bounds,  # (west, south, east, north)
                    "ndvi_url": f"/api/ndvi-image?field_id={fid}&date={day}&mode=ndvi",
                    "zones_url": f"/api/ndvi-image?field_id={fid}&date={day}&mode=zones",
                }
        except SatelliteError as exc:
            log.warning("satellite failed: %s", exc)
            ndvi, errors["satellite"] = None, str(exc)
        try:
            water = water_future.result()
        except (WeatherError, WaterBalanceError) as exc:
            log.warning("weather/water balance failed: %s", exc)
            water, errors["weather"] = None, str(exc)

    if ndvi is None and water is None:
        raise HTTPException(status_code=503, detail=errors)

    weather = water["weather"] if water else None
    balance = water["water_balance"] if water else None
    facts = evaluate(today, fid, req.crop, ndvi, zones, balance, weather)

    result = {
        "status": facts["status"],
        "confidence": facts["confidence"],
        "advice": build_advice_llm(facts) if (req.use_llm and llm_providers()) else build_all(facts),
        "llm_available": bool(llm_providers()),
        "facts": facts,
        "field_id": fid,
        "field": {"area_ha": round(area / 10_000, 2), "area_acres": round(area / SQ_M_PER_ACRE, 2),
                  "approx_pixels": round(area / 100)},
        "request": {"crop": req.crop,
                    "sowing_date": req.sowing_date.isoformat() if req.sowing_date else None,
                    "soil": req.soil,
                    "days_back": days_back,
                    "irrigations": irrigations,
                    "as_of_date": req.as_of_date.isoformat() if req.as_of_date else None},
        "ndvi": ndvi,
        "zones": zones,
        "weather": weather,
        "water_balance": balance,
        "notes": water["notes"] if water else [],
        "errors": errors,
        "cached": False,
    }
    # Don't freeze an incomplete result for the whole day
    if not errors and not (ndvi and ndvi["timing"]["scenes_failed"]):
        daily_cache.put(cache_key, result)
    return dict(result, advice=sign_advice(result["advice"]))