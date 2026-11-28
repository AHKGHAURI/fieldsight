"""Engine 3: root-zone water balance ("soil bucket") and irrigation timing (build guide section 5.3).

Each day: ETc = Kc x ET0; effective rain = 0.8 x rain if rain >= 5 mm else 0;
depletion += ETc - effective rain - irrigation, kept between 0 (field capacity) and TAW.
Irrigate when depletion reaches RAW = p x TAW. Pure functions: weather is passed in.
"""
import json
from datetime import date
from pathlib import Path

_TABLE = json.loads((Path(__file__).parent / "data" / "crops.json").read_text(encoding="utf-8"))
CROPS: dict = _TABLE["crops"]
SOIL_TAW_PER_M: dict = _TABLE["soil_taw_mm_per_m"]
STAGE_NAMES: list = _TABLE["stage_names"]
P_DEFAULT: float = _TABLE["depletion_fraction_p"]

LIGHT_RAIN_MM = 5.0        # showers below this are ignored (mostly evaporate)
RAIN_EFFICIENCY = 0.8


class WaterBalanceError(ValueError):
    """Inputs cannot produce a meaningful balance."""


def kc_for(crop: str, das: int) -> tuple[float, int]:
    """Crop coefficient and stage index for days after sowing (last stage value after the season)."""
    stages = CROPS[crop]["kc_stages"]
    for i, (start, end, kc) in enumerate(stages):
        if start <= das < end:
            return kc, i
    return stages[-1][2], len(stages) - 1


def season_length(crop: str) -> int:
    return CROPS[crop]["kc_stages"][-1][1]


def effective_rain(rain_mm: float) -> float:
    return RAIN_EFFICIENCY * rain_mm if rain_mm >= LIGHT_RAIN_MM else 0.0


def run_balance(days: list[dict], crop: str, sowing_date: date, soil: str, today: date,
                irrigations: list[dict] | None = None, depletion_start: float = 0.0,
                p: float = P_DEFAULT) -> dict:
    """Run the bucket over `days` (sorted rows with date, et0, rain, is_forecast).

    irrigations: [{"date": "YYYY-MM-DD", "depth_mm": float | None}]; None depth = refilled to field capacity.
    The bucket starts at `depletion_start` on the first day on/after sowing.
    """
    if crop not in CROPS:
        raise WaterBalanceError(f"Unknown crop '{crop}'")
    if soil not in SOIL_TAW_PER_M:
        raise WaterBalanceError(f"Unknown soil '{soil}'")
    root_depth = CROPS[crop]["root_depth_m"]
    taw = SOIL_TAW_PER_M[soil] * root_depth
    raw = p * taw
    events = {e["date"]: e.get("depth_mm") for e in (irrigations or [])}

    dep = float(depletion_start)
    rows, irrigate_by = [], None
    depletion_now = dep  # end of the last completed (non-forecast) day
    for d in days:
        day = date.fromisoformat(d["date"])
        das = (day - sowing_date).days
        if das < 0:
            continue
        kc, stage = kc_for(crop, das)
        etc = kc * d["et0"]
        rain_eff = effective_rain(d["rain"])
        dep = dep + etc - rain_eff
        irrigated = d["date"] in events
        if irrigated:
            depth = events[d["date"]]
            dep = 0.0 if depth is None else dep - float(depth)
        dep = min(max(dep, 0.0), taw)
        rows.append({
            "date": d["date"], "das": das, "kc": kc, "et0": d["et0"], "etc": round(etc, 2),
            "rain": d["rain"], "rain_eff": round(rain_eff, 1), "irrigated": irrigated,
            "depletion_mm": round(dep, 1), "is_forecast": d["is_forecast"],
        })
        if not d["is_forecast"]:
            depletion_now = dep
        elif irrigated and day == today:
            # Today is still "forecast" (the day isn't over), but an irrigation logged today has
            # already refilled the soil: "now" must include it, or the advice keeps saying "irrigate today"
            depletion_now = dep
        elif irrigate_by is None and dep >= raw:
            irrigate_by = d["date"]

    das_today = (today - sowing_date).days
    kc_today, stage_today = kc_for(crop, max(das_today, 0))
    irrigate_now = depletion_now >= raw
    if irrigate_now:
        irrigate_by = today.isoformat()
    depth_basis = depletion_now if irrigate_now else next(
        (r["depletion_mm"] for r in rows if r["date"] == irrigate_by), None)

    return {
        "crop": crop, "soil": soil, "sowing_date": sowing_date.isoformat(),
        "days_after_sowing": das_today,
        "stage": STAGE_NAMES[stage_today], "kc_today": kc_today,
        "beyond_season": das_today >= season_length(crop),
        "taw_mm": round(taw, 1), "raw_mm": round(raw, 1), "p": p, "root_depth_m": root_depth,
        "depletion_now_mm": round(depletion_now, 1),
        "irrigate_now": irrigate_now,
        "irrigate_by": irrigate_by,  # None: not needed within the forecast window
        "days_until_irrigation": None if irrigate_by is None else (date.fromisoformat(irrigate_by) - today).days,
        # net depth to bring the root zone back to field capacity, rounded to 5 mm
        "suggested_depth_mm": None if depth_basis is None else int(5 * round(depth_basis / 5)),
        "daily": rows,
    }


def simulate_season(days: list[dict], crop: str, sowing_date: date, soil: str, policy: str,
                    every_days: int = 10, depth_mm: float = 75.0, p: float = P_DEFAULT) -> dict:
    """Replay a past season day by day with real weather under one irrigation policy (Season Replay).

    policy "app":   irrigate on the day the soil-water deficit reaches RAW (what the app would advise).
    policy "fixed": irrigate every `every_days` days after sowing, whatever the soil (a habit schedule).
    Each irrigation applies `depth_mm` (a typical flood irrigation). Water beyond the deficit drains below
    the roots and is counted as lost. A "stress day" ends with the deficit above RAW.
    days: rows with date, et0, rain (past, observed). The soil is full at sowing.
    """
    if crop not in CROPS:
        raise WaterBalanceError(f"Unknown crop '{crop}'")
    if soil not in SOIL_TAW_PER_M:
        raise WaterBalanceError(f"Unknown soil '{soil}'")
    if policy not in ("app", "fixed"):
        raise WaterBalanceError(f"Unknown policy '{policy}'")
    taw = SOIL_TAW_PER_M[soil] * CROPS[crop]["root_depth_m"]
    raw = p * taw
    dep, last_irrigation = 0.0, sowing_date
    rows, events, stress_days, lost = [], [], 0, 0.0
    for d in days:
        day = date.fromisoformat(d["date"])
        das = (day - sowing_date).days
        if das < 0:
            continue
        kc, _ = kc_for(crop, das)
        dep = min(max(dep + kc * d["et0"] - effective_rain(d["rain"]), 0.0), taw)
        due = dep >= raw if policy == "app" else das > 0 and (day - last_irrigation).days >= every_days
        if due:
            refill = min(depth_mm, dep)
            lost += depth_mm - refill
            events.append({"date": d["date"], "deficit_mm": round(dep, 1)})
            dep -= refill
            last_irrigation = day
        if dep >= raw:
            stress_days += 1
        rows.append({"date": d["date"], "depletion_mm": round(dep, 1), "irrigated": due})
    return {
        "policy": policy, "taw_mm": round(taw, 1), "raw_mm": round(raw, 1),
        "irrigations": events, "n_irrigations": len(events),
        "water_mm": round(len(events) * depth_mm, 1), "lost_mm": round(lost, 1),
        "stress_days": stress_days, "daily": rows,
    }
