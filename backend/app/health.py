"""Provider health checks for GET /api/health."""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

from . import config


def _timed_get(url: str, params: dict | None = None) -> dict:
    t0 = time.perf_counter()
    try:
        r = httpx.get(url, params=params, timeout=config.HTTP_TIMEOUT_S)
        r.raise_for_status()
        return {"status": "ok", "latency_ms": round((time.perf_counter() - t0) * 1000)}
    except Exception as exc:  # report, never crash the health endpoint
        return {"status": "down", "error": type(exc).__name__}


def check_satellite() -> dict:
    return _timed_get(f"{config.STAC_URL}/collections/{config.S2_COLLECTION}")


def check_weather() -> dict:
    return _timed_get(config.OPEN_METEO_URL,
                      {"latitude": 31.4, "longitude": 73.1, "daily": "et0_fao_evapotranspiration",
                       "forecast_days": 1})


def check_llm() -> dict:
    if config.GEMINI_API_KEY or config.GROQ_API_KEY:
        return {"status": "configured"}
    return {"status": "fallback", "note": "no LLM key; Urdu template advisory will be used"}


def check_tts() -> dict:
    if config.GEMINI_API_KEY:
        return {"status": "configured", "provider": "gemini", "models": config.TTS_MODELS}
    return {"status": "fallback", "note": "no TTS provider; browser voice will be used"}


CHECKS = {"satellite": check_satellite, "weather": check_weather, "llm": check_llm, "tts": check_tts}


def run_checks(checks: dict | None = None) -> dict:
    checks = checks or CHECKS
    with ThreadPoolExecutor(max_workers=len(checks)) as ex:
        futures = {name: ex.submit(fn) for name, fn in checks.items()}
        providers = {name: f.result() for name, f in futures.items()}
    # Core = data sources the analysis cannot work without
    core_ok = all(providers[k]["status"] == "ok" for k in ("satellite", "weather") if k in providers)
    return {"status": "ok" if core_ok else "degraded", "providers": providers}


# The full check contacts the satellite catalogue and the weather service (about 2 s), and the app,
# monitors and the warning bar may call it often: reuse the answer for HEALTH_CACHE_S seconds.
_cache_lock = threading.Lock()
_cached: tuple[float, dict] | None = None


def cached_checks(now: float | None = None) -> dict:
    global _cached
    now = time.monotonic() if now is None else now
    with _cache_lock:
        if _cached and now - _cached[0] < config.HEALTH_CACHE_S:
            return _cached[1]
    result = run_checks()
    with _cache_lock:
        _cached = (now, result)
    return result


def clear_cache() -> None:
    global _cached
    with _cache_lock:
        _cached = None
