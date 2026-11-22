"""Combines weather and the water balance for one field (Engines 2+3 glue)."""
from datetime import date, timedelta

from shapely.geometry import shape

from . import config
from .waterbalance import run_balance
from .weather import fetch_daily

WEATHER_CHART_PAST_DAYS = 14


def weather_and_balance(polygon: dict, today: date, crop: str | None, sowing_date: date | None,
                        soil: str, irrigations: list[dict]) -> dict:
    c = shape(polygon).centroid
    # Wide enough that a Season Replay from sowing to today is not truncated
    window_start = today - timedelta(days=config.WATER_BALANCE_MAX_DAYS)
    have_crop = crop is not None and sowing_date is not None

    start = max(sowing_date, window_start) if have_crop else today - timedelta(days=WEATHER_CHART_PAST_DAYS)
    past_days = max((today - start).days, WEATHER_CHART_PAST_DAYS)
    rows = fetch_daily(c.y, c.x, past_days, today=today)

    chart_from = (today - timedelta(days=WEATHER_CHART_PAST_DAYS)).isoformat()
    next3 = [r for r in rows if today.isoformat() <= r["date"] < (today + timedelta(days=3)).isoformat()]
    weather = {
        "location": {"lat": round(c.y, 4), "lon": round(c.x, 4)},
        "daily": [{k: r[k] for k in ("date", "et0", "rain", "tmax", "tmin", "is_forecast")}
                  for r in rows if r["date"] >= chart_from],
        "next_3d": {"rain_mm": round(sum(r["rain"] for r in next3), 1),
                    "et0_mm": round(sum(r["et0"] for r in next3), 1)},
    }

    if not have_crop:
        return {"weather": weather, "water_balance": None,
                "notes": ["Add crop and sowing date to get irrigation timing."]}

    notes = []
    full_resets = [e for e in irrigations if e.get("depth_mm") is None and e["date"] >= start.isoformat()]
    start_assumed = sowing_date < window_start and not full_resets
    if start_assumed:
        notes.append(f"Sowing was more than {config.WATER_BALANCE_MAX_DAYS} days ago: the soil is assumed full "
                     f"on {start.isoformat()}. Tap 'I irrigated' after the next irrigation for accurate advice.")
    if crop == "rice":
        notes.append("Rice is usually kept flooded; this soil-bucket model suits upland crops, "
                     "so treat the timing as indicative.")

    balance = run_balance([r for r in rows if r["date"] >= start.isoformat()], crop, sowing_date, soil,
                          today, irrigations=irrigations)
    balance["start"] = {"date": start.isoformat(), "assumed_full": True, "start_assumed": start_assumed}
    if balance["beyond_season"]:
        notes.append("The typical season for this crop is over; it may already be harvested.")
    return {"weather": weather, "water_balance": balance, "notes": notes}