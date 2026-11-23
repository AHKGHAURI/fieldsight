"""Season Replay: run a past (or current) season again and compare the app's advice with a habit schedule.

Uses the same engines as /api/analyze:
- satellite NDVI for sowing -> end (scenes are cached per field, so a replay after an analysis is fast);
- observed daily weather for the season (Open-Meteo, historical API for old dates);
- the FAO-56 soil-water model, run day by day under two policies (waterbalance.simulate_season):
  "app" irrigates when the deficit reaches RAW, "fixed" irrigates every N days.

Honest limits (also shown in the app): the replay uses the weather that actually happened, where the live app
would have used a forecast, and it assumes the farmer irrigates on the day the app says so.
Weekly crop-health checks use only the images available up to that week (haze cleaning is re-run on the
truncated series), so the replay never "sees the future".
"""
from datetime import date, timedelta

from shapely.geometry import shape

from . import config
from .geo import area_m2
from .rules import INITIAL_STAGE, R2_NDVI_DROP, RIPENING_STAGE, ndvi_drop
from .satellite import ndvi_series
from .timeseries import clean_series
from .waterbalance import STAGE_NAMES, kc_for, season_length, simulate_season
from .weather import fetch_daily

STEP_DAYS = 7


def _weekly(series: list[dict], crop: str, sowing: date, end: date, app: dict, fixed: dict) -> list[dict]:
    """One snapshot per week: latest clear NDVI known then, a falling-vigour warning, irrigations that week."""
    raw_points = [{k: p[k] for k in ("date", "ndvi", "clear_fraction")} for p in series]
    weeks, start = [], sowing
    while start <= end:
        stop = min(start + timedelta(days=STEP_DAYS - 1), end)
        known = clean_series([p for p in raw_points if p["date"] <= stop.isoformat()], config.S2_MIN_CLEAR_FRACTION)
        good = [p for p in known if p["status"] == "ok"]
        das = (stop - sowing).days
        stage = STAGE_NAMES[kc_for(crop, das)[1]]
        drop = ndvi_drop(known)
        warn = bool(drop and drop["drop"] > R2_NDVI_DROP and stage not in (RIPENING_STAGE, INITIAL_STAGE)
                    and start.isoformat() <= drop["to_date"] <= stop.isoformat())
        in_week = lambda evs: [e["date"] for e in evs if start.isoformat() <= e["date"] <= stop.isoformat()]  # noqa: E731
        weeks.append({
            "start": start.isoformat(), "end": stop.isoformat(), "das": das, "stage": stage,
            "ndvi": good[-1]["ndvi"] if good else None, "ndvi_date": good[-1]["date"] if good else None,
            "vigour_falling": {"drop": drop["drop"], "from_date": drop["from_date"], "to_date": drop["to_date"]} if warn else None,
            "app_irrigations": in_week(app["irrigations"]), "fixed_irrigations": in_week(fixed["irrigations"]),
        })
        start = stop + timedelta(days=1)
    return weeks


def replay_season(polygon: dict, crop: str, sowing: date, soil: str, end: date,
                  every_days: int, depth_mm: float) -> dict:
    """Everything the Season Replay screen shows. `end` is clipped to the crop's typical season length."""
    end = min(end, sowing + timedelta(days=season_length(crop) - 1))
    days = (end - sowing).days + 1

    ndvi = ndvi_series(polygon, days + 7, end)
    for k in ("_latest_array", "_latest_meta", "field_id"):
        ndvi.pop(k, None)
    series = [p for p in ndvi["series"] if p["date"] >= sowing.isoformat()]

    c = shape(polygon).centroid
    weather = [r for r in fetch_daily(c.y, c.x, days, today=end + timedelta(days=1))
               if sowing.isoformat() <= r["date"] <= end.isoformat()]

    app = simulate_season(weather, crop, sowing, soil, "app", depth_mm=depth_mm)
    fixed = simulate_season(weather, crop, sowing, soil, "fixed", every_days=every_days, depth_mm=depth_mm)
    area = area_m2(polygon)
    saved_mm = fixed["water_mm"] - app["water_mm"]
    weeks = _weekly(series, crop, sowing, end, app, fixed)
    return {
        "crop": crop, "sowing_date": sowing.isoformat(), "end_date": end.isoformat(), "days": days,
        "settings": {"every_days": every_days, "depth_mm": depth_mm, "pump_m3_per_hour": config.PUMP_M3_PER_HOUR},
        "area_m2": round(area),
        "summary": {
            "app_irrigations": app["n_irrigations"], "fixed_irrigations": fixed["n_irrigations"],
            "app_water_mm": app["water_mm"], "fixed_water_mm": fixed["water_mm"],
            "saved_mm": round(saved_mm, 1), "saved_m3": round(saved_mm / 1000 * area),
            "saved_irrigations": fixed["n_irrigations"] - app["n_irrigations"],
            "saved_pump_hours": round(saved_mm / 1000 * area / config.PUMP_M3_PER_HOUR, 1),
            "app_stress_days": app["stress_days"], "fixed_stress_days": fixed["stress_days"],
            "app_lost_mm": app["lost_mm"], "fixed_lost_mm": fixed["lost_mm"],
            "rain_mm": round(sum(r["rain"] for r in weather), 1),
            "warnings": sum(1 for w in weeks if w["vigour_falling"]),
        },
        "raw_mm": app["raw_mm"], "taw_mm": app["taw_mm"],
        "daily": [{"date": a["date"], "app": a["depletion_mm"], "fixed": f["depletion_mm"],
                   "app_irrigated": a["irrigated"], "fixed_irrigated": f["irrigated"], "rain": w["rain"]}
                  for a, f, w in zip(app["daily"], fixed["daily"], weather)],
        "ndvi": series,
        "weeks": weeks,
        "caveats": ["observed_weather", "same_day_irrigation", "fixed_depth"],
    }
