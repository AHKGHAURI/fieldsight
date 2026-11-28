"""Engine 4: status rules R1-R6 and confidence (build guide section 5.4). Pure functions.

Output is the "facts" dict (section 5.5): every number the advice may mention lives here, and each
reason is a code + parameters, so templates or an LLM only phrase facts and cannot invent numbers.
"""
from datetime import date

GREEN, YELLOW, RED = "green", "yellow", "red"
_LEVEL = {GREEN: 0, YELLOW: 1, RED: 2}
_BY_LEVEL = {v: k for k, v in _LEVEL.items()}

# Thresholds from the build guide (tune during validation)
R1_DUE_WITHIN_DAYS = 3
R2_NDVI_DROP = 0.08
R2_MIN_GAP_DAYS = 5
R3_WEAK_SHARE_PCT = 25.0
R3_MIN_GAP = 0.1
R4_RAIN_MM = 10.0
R4_WINDOW_DAYS = 2
R5_STALE_DAYS = 10
MEDIUM_AGE_DAYS = 5          # data older than this is "medium" confidence
MIN_CONFIDENT_PIXELS = 50    # fewer clear pixels -> at most medium confidence
RIPENING_STAGE = "late-season"
# Right after sowing NDVI shows the previous crop, residue and land preparation, not this crop
INITIAL_STAGE = "initial"

_CONF = ["low", "medium", "high"]


def _raise(status: str, to: str) -> str:
    return _BY_LEVEL[max(_LEVEL[status], _LEVEL[to])]


def ndvi_drop(series: list[dict]) -> dict | None:
    """Drop between the last clear scene and the previous clear scene at least R2_MIN_GAP_DAYS earlier."""
    good = [p for p in series if p["status"] == "ok"]
    if len(good) < 2:
        return None
    last = good[-1]
    last_d = date.fromisoformat(last["date"])
    for prev in reversed(good[:-1]):
        gap = (last_d - date.fromisoformat(prev["date"])).days
        if gap >= R2_MIN_GAP_DAYS:
            return {"from": prev["ndvi"], "to": last["ndvi"], "drop": round(prev["ndvi"] - last["ndvi"], 3),
                    "from_date": prev["date"], "to_date": last["date"], "days": gap}
    return None


def rain_next(weather_daily: list[dict], today: date, days: int) -> float:
    end = date.fromordinal(today.toordinal() + days).isoformat()
    return round(sum(r["rain"] for r in weather_daily if today.isoformat() <= r["date"] < end), 1)


def evaluate(today: date, field_id: str, crop: str | None, ndvi: dict | None, zones: dict | None,
             water_balance: dict | None, weather: dict | None) -> dict:
    """Apply R1-R6 and return the facts dict."""
    status, reasons, conf = GREEN, [], []
    action = None
    wb = water_balance

    # --- R1 irrigation due -------------------------------------------------------------------
    r1 = False
    history_unknown = bool(wb and wb.get("start", {}).get("history_unknown"))
    if history_unknown:
        # No irrigation logged since sowing and the model would already have run dry: we don't know
        # the real soil water, so ask for the last irrigation instead of a (likely false) red alarm
        action = "ask_last_irrigation"
        reasons.append({"code": "ask_last_irrigation"})
    elif wb:
        if wb["irrigate_now"]:
            status, r1, action = RED, True, "irrigate_now"
            reasons.append({"code": "irrigate_now", "depth_mm": wb["suggested_depth_mm"]})
        elif wb["days_until_irrigation"] is not None and wb["days_until_irrigation"] <= R1_DUE_WITHIN_DAYS:
            status, r1, action = YELLOW, True, "irrigate_soon"
            reasons.append({"code": "irrigate_soon", "days": wb["days_until_irrigation"],
                            "date": wb["irrigate_by"], "depth_mm": wb["suggested_depth_mm"]})
        elif wb["irrigate_by"]:
            action = "irrigate_later"
            reasons.append({"code": "irrigate_later", "days": wb["days_until_irrigation"], "date": wb["irrigate_by"]})
        else:
            action = "no_irrigation_this_week"
            reasons.append({"code": "no_irrigation_this_week"})
    else:
        reasons.append({"code": "need_crop_info"})

    # --- R4 rain expected: delay irrigation advice -------------------------------------------
    rain2 = rain_next(weather["daily"], today, R4_WINDOW_DAYS) if weather else 0.0
    if r1 and rain2 >= R4_RAIN_MM:
        if action == "irrigate_now":
            # Crop is already short of water — keep irrigate-now, but mention the coming rain
            reasons.append({"code": "rain_expected", "rain_mm": rain2})
        else:
            action = "wait_for_rain"
            status = YELLOW  # rain should cover the need; red only if it does not come
            reasons.append({"code": "rain_expected", "rain_mm": rain2})

    # --- R2 possible crop stress -------------------------------------------------------------
    stage = wb["stage"] if wb else None
    drop = ndvi_drop(ndvi["series"]) if ndvi else None
    beyond_season = bool(wb and wb.get("beyond_season"))
    if (drop and drop["drop"] > R2_NDVI_DROP and stage not in (RIPENING_STAGE, INITIAL_STAGE)
            and not beyond_season):
        status = _raise(_raise(status, YELLOW), RED if r1 else YELLOW)
        reasons.append({"code": "vigour_falling", "drop": drop["drop"], "days": drop["days"]})

    # --- R3 uneven field -----------------------------------------------------------------------
    wz = zones.get("weak_zone") if zones and zones.get("available") else None
    r3 = bool(wz and wz["share_pct"] > R3_WEAK_SHARE_PCT and wz["gap_vs_rest"] >= R3_MIN_GAP)
    if r3:
        status = _raise(status, YELLOW)
        reasons.append({"code": "weak_zone", "share_pct": wz["share_pct"], "location": wz["location"]})

    # --- Confidence (R5 stale data, pixels, sowing date, assumed start) ----------------------
    summary = ndvi["summary"] if ndvi else None
    age = summary["data_age_days"] if summary else None
    if age is None:
        conf.append(("low", "no_clear_image"))
        reasons.append({"code": "no_clear_image"})
    elif age > R5_STALE_DAYS:
        conf.append(("low", "stale_image"))
        reasons.append({"code": "stale_image", "days": age})
    elif age > MEDIUM_AGE_DAYS:
        conf.append(("medium", "image_age"))
    if zones and zones.get("available") and zones["n_pixels"] < MIN_CONFIDENT_PIXELS:
        conf.append(("medium", "few_pixels"))
    if not wb:
        conf.append(("medium", "no_sowing_date"))
    elif history_unknown:
        conf.append(("low", "irrigation_history_unknown"))
    elif wb.get("start", {}).get("start_assumed"):
        conf.append(("low", "irrigation_history_unknown"))
        reasons.append({"code": "tell_last_irrigation"})
    if not weather:
        conf.append(("low", "no_weather"))
    confidence = min((c for c, _ in conf), key=_CONF.index, default="high")

    # --- R6 healthy ---------------------------------------------------------------------------
    # Don't claim "healthy" when we had no crop info or no clear image to actually inspect
    _no_check = any(r["code"] in ("need_crop_info", "no_clear_image") for r in reasons)
    if status == GREEN and not _no_check:
        reasons.append({"code": "healthy"})

    latest = summary["latest"] if summary else None
    return {
        "field_id": field_id,
        "crop": crop,
        "days_after_sowing": wb["days_after_sowing"] if wb else None,
        "stage": stage,
        "status": status,
        "confidence": confidence,
        "confidence_factors": [why for _, why in conf],
        "action": action,
        "irrigate_by": wb["irrigate_by"] if wb and not history_unknown else None,
        "suggested_depth_mm": wb["suggested_depth_mm"] if wb and r1 else None,
        "ndvi_latest": None if not latest else {
            "value": latest["value"], "date": latest["date"], "trend_per_10d": summary["trend_per_10d"]},
        # Only when R3 fires: the advice must not mention a zone the rules judged too small
        "weak_zone": {"share_pct": wz["share_pct"], "location": wz["location"]} if r3 else None,
        "weather_next_3d": weather["next_3d"] if weather else None,
        "rain_next_2d_mm": rain2,
        "data_age_days": age,
        "reasons": reasons,
    }