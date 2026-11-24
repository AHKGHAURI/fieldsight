"""Engine input: daily weather and FAO-56 reference evapotranspiration (ET0) from Open-Meteo.

Open-Meteo computes ET0 with the FAO Penman-Monteith method, so we don't have to.
Data: Open-Meteo (CC BY 4.0), credited in the README.
"""
from datetime import date, timedelta

import httpx

from . import config
from .cache import PastWeatherCache, WeatherCache
from .clock import today_pk


class WeatherError(RuntimeError):
    """Weather service unavailable or returned unusable data."""


def fetch_daily(lat: float, lon: float, past_days: int, today: date | None = None,
                cache: WeatherCache | None = None) -> list[dict]:
    """Daily rows for `past_days` before today, today, and the forecast after it.

    Each row: {date, et0, rain, tmax, tmin, is_forecast}. Today counts as forecast (the day is not over).
    """
    today = today or today_pk()
    past_days = max(1, int(past_days))  # no upper cap: _request picks the historical API when needed
    lat, lon = round(lat, 2), round(lon, 2)  # ~1 km grid: nearby fields share one cached request
    if cache is None:
        # Every row (including the "forecast" days after `today`) already happened: observed data never changes
        all_past = today + timedelta(days=config.WEATHER_FORECAST_DAYS) < today_pk()
        cache = (PastWeatherCache(config.CACHE_DIR, config.WEATHER_PAST_TTL_S) if all_past
                 else WeatherCache(config.CACHE_DIR, config.WEATHER_CACHE_TTL_S))
    key = f"{lat}_{lon}_{past_days}_{today.isoformat()}"

    rows = cache.get(key)
    if rows is None:
        rows = _request(lat, lon, past_days, today)
        cache.put(key, rows)
    for r in rows:
        r["is_forecast"] = r["date"] >= today.isoformat()
    return rows


_DAILY_VARS = "et0_fao_evapotranspiration,precipitation_sum,temperature_2m_max,temperature_2m_min"


def _request(lat: float, lon: float, past_days: int, today: date) -> list[dict]:
    # Use the forecast API only when the whole window fits in its 92-day past limit AND today is real.
    # Otherwise (Season Replay, or a sowing > 92 days ago) use the historical-forecast API, which stores
    # the forecast as it was issued on that date — matching what a farmer would have seen.
    use_forecast = past_days <= config.WEATHER_PAST_DAYS_MAX and today >= today_pk()
    if use_forecast:
        url = config.OPEN_METEO_URL
        params = {
            "latitude": lat, "longitude": lon, "daily": _DAILY_VARS,
            "past_days": past_days, "forecast_days": config.WEATHER_FORECAST_DAYS,
            "timezone": "Asia/Karachi",
        }
    else:
        url = config.OPEN_METEO_HISTORICAL_URL
        start = today - timedelta(days=past_days - 1)
        end = today + timedelta(days=config.WEATHER_FORECAST_DAYS - 1)
        params = {
            "latitude": lat, "longitude": lon, "daily": _DAILY_VARS,
            "start_date": start.isoformat(), "end_date": end.isoformat(),
            "timezone": "Asia/Karachi",
        }
    last_exc = None
    for _ in range(2):
        try:
            r = httpx.get(url, params=params, timeout=20)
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