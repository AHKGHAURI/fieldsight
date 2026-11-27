"""FieldSight API entry point. Run: uvicorn app.main:app --reload (from backend/)."""
import hashlib
import logging
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import date, timedelta

from typing import Literal

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from . import accounts, config, samples
from .cache import AdviceCache, DailyCache, SceneCache, install_seed, prune
from .clock import today_pk
from .advisor import build_all
from .llm import build_advice_llm
from .llm import providers as llm_providers
from .overlay import render_png, to_lonlat
from .rules import evaluate
from .zones import analyze_zones
from .geo import SQ_M_PER_ACRE, FieldGeometryError, area_m2, field_id, normalize_polygon
from .health import cached_checks
from .ratelimit import limit
from .replay import replay_season
from .signing import sign_advice, verify
from .satellite import SatelliteError, ndvi_series
from .schemas import AdviceRequest, AnalyzeRequest, LogInRequest, ReplayRequest, ResetRequest, SignUpRequest, TTSRequest
from .tts import TTSError, synthesize
from .tts import available as tts_available
from .water import weather_and_balance
from .waterbalance import CROPS, WaterBalanceError
from .weather import WeatherError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)

def _housekeeping(stop: threading.Event) -> None:
    """Prune the cache now and then once a day, until the server stops."""
    while True:
        try:
            removed = prune(config.CACHE_DIR)
            if removed:
                log.info("cache cleanup removed %s", removed)
        except Exception:  # never let cleanup take the server down
            log.exception("cache cleanup failed")
        if stop.wait(24 * 3600):
            return


def _warm_voice(result: dict) -> None:
    """Make the Urdu audio a sample's dashboard will play (AI wording if available, else the template)."""
    if not tts_available():
        return
    words = advice(AdviceRequest(**result["facts"])) if result.get("llm_available") else result["advice"]
    synthesize(words["ur"]["text"], "ur")  # cached on disk: the first "Listen" is then instant


@asynccontextmanager
async def lifespan(_app):
    stop = threading.Event()
    if config.CACHE_PRUNE:
        threading.Thread(target=_housekeeping, args=(stop,), daemon=True, name="cache-cleanup").start()
    if config.WARM_SAMPLES:  # sample fields answer instantly in demos (see samples.py)
        threading.Thread(target=samples.warm_loop, args=(analyze, replay, stop, _warm_voice),
                         daemon=True, name="warm-samples").start()
    yield
    stop.set()


app = FastAPI(
    lifespan=lifespan,
    title="FieldSight API",
    description="Satellite crop health and irrigation advisory (decision support, not an irrigation controller).",
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=config.CORS_ORIGIN_REGEX,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request, call_next):
    """One log line per API request: method, path, status and time taken (no query strings or bodies)."""
    t0 = time.perf_counter()
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        log.info("%s %s -> %d in %.0f ms", request.method, request.url.path, response.status_code,
                 (time.perf_counter() - t0) * 1000)
    return response


analysis_slots = threading.BoundedSemaphore(max(1, config.MAX_CONCURRENT_ANALYSES))
daily_cache = DailyCache(config.CACHE_DIR)
if config.SEED_CACHE:  # sample fields' satellite data shipped with the code (fast samples on a fresh host)
    try:
        if (n := install_seed(config.CACHE_DIR)):
            log.info("installed %s shipped cache files into %s", n, config.CACHE_DIR)
    except OSError:
        log.exception("could not install the shipped sample cache")
if config.ON_VERCEL and not config.ADVICE_SIGNING_KEY:
    log.warning("ADVICE_SIGNING_KEY is not set: each Vercel instance makes its own key, so voice may fail (403)")
RESULT_VERSION = "6"  # 5: zones leave out the field-edge pixels; 6: replay reports saved irrigations and pump hours
scene_cache = SceneCache(config.CACHE_DIR)
advice_cache = AdviceCache(config.CACHE_DIR, ttl_s=24 * 3600)
MAX_SEASON_AGE_DAYS = 400


@app.get("/api/health")
def health():
    """Status of satellite, weather, LLM and TTS providers (answer reused for HEALTH_CACHE_S seconds)."""
    return cached_checks()


@app.get("/api/live")
def live():
    """Is the server up? Contacts nothing, answers instantly (for hosting platforms and uptime monitors)."""
    return {"status": "ok"}


# ---- accounts and saved fields --------------------------------------------------------------------
# Errors carry the app's codes in detail.code: name, identifier, password, exists, credentials, recovery

AUTH_STATUS = {"exists": 409, "credentials": 401, "recovery": 401, "too_many_fields": 409}


def _account_error(exc: accounts.AccountError) -> HTTPException:
    return HTTPException(status_code=AUTH_STATUS.get(exc.code, 422), detail={"code": exc.code})


def _token(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip() or None
    return None


def current_user(authorization: str | None = Header(None)) -> dict:
    """The logged-in user from `Authorization: Bearer <token>`, else 401."""
    user = accounts.user_for_token(_token(authorization))
    if user is None:
        raise HTTPException(status_code=401, detail={"code": "session"})
    return user


@app.post("/api/auth/signup", dependencies=[Depends(limit("auth"))])
def signup(req: SignUpRequest):
    """New account: {user, token, recovery_code}. Show the recovery code once; it is the only way to reset."""
    try:
        return accounts.sign_up(req.name, req.identifier, req.password)
    except accounts.AccountError as exc:
        raise _account_error(exc) from exc


@app.post("/api/auth/login", dependencies=[Depends(limit("auth"))])
def login(req: LogInRequest):
    """{user, token}. Wrong number/email and wrong password give the same error."""
    try:
        return accounts.log_in(req.identifier, req.password)
    except accounts.AccountError as exc:
        raise _account_error(exc) from exc


@app.post("/api/auth/reset", dependencies=[Depends(limit("auth"))])
def reset(req: ResetRequest):
    """Recovery code + new password: {user, token, recovery_code (new)}. Other sessions are logged out."""
    try:
        return accounts.reset_password(req.identifier, req.code, req.password)
    except accounts.AccountError as exc:
        raise _account_error(exc) from exc


@app.post("/api/auth/logout", status_code=204)
def logout(authorization: str | None = Header(None)):
    token = _token(authorization)
    if token:
        accounts.log_out(token)
    return Response(status_code=204)


@app.get("/api/me")
def me(user: dict = Depends(current_user)):
    return user


@app.get("/api/fields")
def get_fields(user: dict = Depends(current_user)):
    """The user's saved fields (newest first), as the app stored them."""
    return accounts.list_fields(user["id"])


@app.put("/api/fields/{field_id}")
def put_field(field_id: str, field: dict = Body(...), user: dict = Depends(current_user)):
    if str(field.get("id")) != field_id:
        raise HTTPException(status_code=422, detail={"code": "field"})
    try:
        return accounts.save_field(user["id"], field)
    except accounts.AccountError as exc:
        raise _account_error(exc) from exc


@app.delete("/api/fields/{field_id}", status_code=204)
def remove_field(field_id: str, user: dict = Depends(current_user)):
    accounts.delete_field(user["id"], field_id)
    return Response(status_code=204)


@app.get("/api/ndvi-image")
def ndvi_image(field_id: str = Query(..., pattern=r"^[0-9a-f]{16}$"),
               day: date = Query(..., alias="date"),
               mode: Literal["ndvi", "zones"] = "ndvi",
               palette: Literal["standard", "colorblind"] = "standard"):
    """Transparent PNG of a field's NDVI (or zones) on a date; bounds in the X-Bounds header (W,S,E,N).
    palette: 'standard' (red-yellow-green) or 'colorblind' (set in the app's settings).

    Only works for fields and dates already analysed (pixels come from the scene cache).
    """
    hit = scene_cache.find_by_date(field_id, day.isoformat())
    if hit is None:
        raise HTTPException(status_code=404, detail="No clear image cached for this field and date; analyse first")
    meta, arr = hit
    png, bounds = render_png(arr, meta["crs"], meta["transform"], mode=mode, palette=palette)
    return Response(content=png, media_type="image/png",
                    headers={"X-Bounds": ",".join(map(str, bounds)), "Cache-Control": "public, max-age=86400",
                             "Access-Control-Expose-Headers": "X-Bounds"})


@app.post("/api/replay", dependencies=[Depends(limit("analyze"))])
def replay(req: ReplayRequest):
    """Season Replay: the season again, day by day, with real weather: the app's advice vs irrigating every N days."""
    try:
        polygon = normalize_polygon(req.polygon.model_dump())
    except FieldGeometryError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if area_m2(polygon) / 10_000 > config.MAX_FIELD_HECTARES:
        raise HTTPException(status_code=422, detail="Field is too large")
    real_today = today_pk()
    end = min(req.end_date or real_today, real_today)
    if req.sowing_date >= end:
        raise HTTPException(status_code=422, detail="Sowing date must be before the replay end date")
    if req.sowing_date < real_today - timedelta(days=MAX_SEASON_AGE_DAYS):
        raise HTTPException(status_code=422, detail="Sowing date is more than 400 days ago")

    key = "replay_" + hashlib.sha1((RESULT_VERSION + req.model_dump_json() + end.isoformat()).encode()).hexdigest()[:16]
    cached = daily_cache.get(key)
    if cached:
        return cached
    if not analysis_slots.acquire(timeout=config.ANALYSIS_QUEUE_TIMEOUT_S):
        raise HTTPException(status_code=503, detail="The server is busy; please try again in a minute",
                            headers={"Retry-After": "30"})
    try:
        every = req.every_days or CROPS[req.crop]["habit_interval_days"]
        result = replay_season(polygon, req.crop, req.sowing_date, req.soil, end, every, req.depth_mm)
    except (SatelliteError, WeatherError, WaterBalanceError) as exc:
        log.warning("replay failed: %s", exc)
        raise HTTPException(status_code=503, detail="Satellite or weather data unavailable; try again later") from exc
    finally:
        analysis_slots.release()
    daily_cache.put(key, result)
    return result


@app.get("/api/samples")
def list_samples():
    """Sample fields for "Try a sample field" (kept warm by the server, so they open instantly)."""
    return {"samples": samples.SAMPLES}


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
    # RESULT_VERSION: bump when the analysis logic changes, so results stored earlier today are not reused
    req_hash = hashlib.sha1((RESULT_VERSION + req.model_dump_json(exclude={"polygon"})).encode()).hexdigest()[:10]
    cache_key = f"{fid}_{req_hash}_{today.isoformat()}"
    cached = daily_cache.get(cache_key)
    if cached:
        cached["cached"] = True
        cached["advice"] = sign_advice(cached["advice"])
        return cached

    if not analysis_slots.acquire(timeout=config.ANALYSIS_QUEUE_TIMEOUT_S):
        raise HTTPException(status_code=503, detail="The server is busy with other fields; please try again in a minute",
                            headers={"Retry-After": "30"})
    try:
        return _run_analysis(req, polygon, area, today, days_back, fid, cache_key)
    finally:
        analysis_slots.release()


def _run_analysis(req: AnalyzeRequest, polygon: dict, area: float, today: date, days_back: int,
                  fid: str, cache_key: str) -> dict:
    """The heavy part of /api/analyze (satellite + weather + rules); runs inside an analysis slot."""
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
            log.warning("satellite failed: %s", exc)  # details stay in the server log
            ndvi, errors["satellite"] = None, "unavailable"
        try:
            water = water_future.result()
        except (WeatherError, WaterBalanceError) as exc:
            log.warning("weather/water balance failed: %s", exc)
            water, errors["weather"] = None, "unavailable"

    if ndvi is None and water is None:
        raise HTTPException(status_code=503,
                            detail="Satellite and weather data are both unavailable right now; please try again later")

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
        "note_codes": water.get("note_codes", []) if water else [],
        "errors": errors,
        "cached": False,
    }
    # Don't freeze an incomplete result for the whole day
    if not errors and not (ndvi and ndvi["timing"]["scenes_failed"]):
        daily_cache.put(cache_key, result)
    return dict(result, advice=sign_advice(result["advice"]))


# ---- the app itself (production) -----------------------------------------------------------------
# Mounted last so every /api route above wins. Only when a built frontend is present.
if (config.FRONTEND_DIST / "index.html").is_file():
    from fastapi.staticfiles import StaticFiles

    class AppFiles(StaticFiles):
        """Built frontend. Without cache headers browsers keep an old index.html and run an old app
        after a rebuild, so: hashed files in /assets never change (cache for a year); everything else
        (index.html, sw.js, favicon) must be re-checked on every visit (cheap: 304 when unchanged)."""

        async def get_response(self, path, scope):
            response = await super().get_response(path, scope)
            if response.status_code in (200, 304):
                immutable = path.replace("\\", "/").startswith("assets/")
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if immutable else "no-cache"
            return response

    app.mount("/", AppFiles(directory=config.FRONTEND_DIST, html=True), name="app")
