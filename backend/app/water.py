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
                "notes": ["Add crop and sowing date to get irrigation timing."],
                "note_codes": [{"code": "need_crop_info"}]}

    # notes: English for API readers; note_codes: what the app translates (no English in Urdu mode)
    notes, note_codes = [], []
    full_resets = [e for e in irrigations if e.get("depth_mm") is None and e["date"] >= start.isoformat()]
    start_assumed = sowing_date < window_start and not full_resets
    if start_assumed:
        notes.append(f"Sowing was more than {config.WATER_BALANCE_MAX_DAYS} days ago: the soil is assumed full "
                     f"on {start.isoformat()}. Tap 'I irrigated' after the next irrigation for accurate advice.")
        note_codes.append({"code": "sowing_too_old", "days": config.WATER_BALANCE_MAX_DAYS})
    if crop == "rice":
        notes.append("Rice is usually kept flooded; this soil-bucket model suits upland crops, "
                     "so treat the timing as indicative.")
        note_codes.append({"code": "rice_flooded"})

    balance = run_balance([r for r in rows if r["date"] >= start.isoformat()], crop, sowing_date, soil,
                          today, irrigations=irrigations)
    # The bucket starts full at sowing. With no irrigation logged since sowing, once the model says the
    # soil ran dry on a past day it is only guessing: real farmers irrigated meanwhile. Then we must ask
    # for the last irrigation date instead of raising a false "irrigate today" alarm.
    logged_since_sowing = any(e["date"] >= sowing_date.isoformat() for e in irrigations)
    dried_in_past = any(not r["is_forecast"] and r["depletion_mm"] >= balance["raw_mm"] for r in balance["daily"])
    history_unknown = not logged_since_sowing and dried_in_past
    balance["start"] = {"date": start.isoformat(), "assumed_full": True, "start_assumed": start_assumed,
                        "history_unknown": history_unknown}
    if balance["beyond_season"]:
        notes.append("The typical season for this crop is over; it may already be harvested.")
        note_codes.append({"code": "season_over"})
    return {"weather": weather, "water_balance": balance, "notes": notes, "note_codes": note_codes}