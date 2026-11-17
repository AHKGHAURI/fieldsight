"""Engine input: daily weather and FAO-56 reference evapotranspiration (ET0) from Open-Meteo.

Open-Meteo computes ET0 with the FAO Penman-Monteith method, so we don't have to.
Data: Open-Meteo (CC BY 4.0), credited in the README.
"""
from datetime import date

import httpx

from . import config
from .cache import WeatherCache


class WeatherError(RuntimeError):
    """Weather service unavailable or returned unusable data."""


def fetch_daily(lat: float, lon: float, past_days: int, today: date | None = None,
                cache: WeatherCache | None = None) -> list[dict]:
    """Daily rows for `past_days` before today, today, and the forecast after it.

    Each row: {date, et0, rain, tmax, tmin, is_forecast}. Today counts as forecast (the day is not over).
    """
    today = today or date.today()
    past_days = max(1, min(int(past_days), config.WEATHER_PAST_DAYS_MAX))
    lat, lon = round(lat, 2), round(lon, 2)  # ~1 km grid: nearby fields share one cached request
    cache = cache or WeatherCache(config.CACHE_DIR, config.WEATHER_CACHE_TTL_S)
    key = f"{lat}_{lon}_{past_days}_{today.isoformat()}"

    rows = cache.get(key)
    if rows is None:
        rows = _request(lat, lon, past_days)
        cache.put(key, rows)
    for r in rows:
        r["is_forecast"] = r["date"] >= today.isoformat()
    return rows


def _request(lat: float, lon: float, past_days: int) -> list[dict]:
    params = {
        "latitude": lat, "longitude": lon,
        "daily": "et0_fao_evapotranspiration,precipitation_sum,temperature_2m_max,temperature_2m_min",
        "past_days": past_days, "forecast_days": config.WEATHER_FORECAST_DAYS,
        "timezone": "Asia/Karachi",
    }
    last_exc = None
    for _ in range(2):
        try:
            r = httpx.get(config.OPEN_METEO_URL, params=params, timeout=20)
            r.raise_for_status()
            return _parse(r.json())
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            last_exc = exc
    raise WeatherError(f"Weather service failed: {last_exc}")


def _parse(payload: dict) -> list[dict]:
    d = payload["daily"]
    et0_known = [v for v in d["et0_fao_evapotranspiration"] if v is not None]
    if not et0_known:
        raise ValueError("no ET0 values")
    et0_fill = sum(et0_known) / len(et0_known)
    rows = []
    for i, day in enumerate(d["time"]):
        et0 = d["et0_fao_evapotranspiration"][i]
        rows.append({
            "date": day,
            "et0": round(et0 if et0 is not None else et0_fill, 2),
            "rain": round(d["precipitation_sum"][i] or 0.0, 1),
            "tmax": d["temperature_2m_max"][i],
            "tmin": d["temperature_2m_min"][i],
            "et0_filled": et0 is None,  # missing value replaced by the period mean
        })
    return rows
