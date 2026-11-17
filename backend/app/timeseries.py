"""Cleaning and summarising an NDVI time series (build guide section 5.1). Pure functions, no I/O."""
from datetime import date
from statistics import median

HAZE_DROP = 0.2  # a single-scene drop larger than this that recovers next scene is treated as haze


def clean_series(points: list[dict], min_clear: float) -> list[dict]:
    """Label each scene and add a smoothed value.

    points: [{"date": "YYYY-MM-DD", "ndvi": float|None, "clear_fraction": float, ...}] sorted by date.
    Returns new dicts with "status" in {"ok", "haze", "cloudy"} and "smoothed" (None unless status ok).
    """
    out = [dict(p) for p in points]
    usable = [i for i, p in enumerate(out) if p["ndvi"] is not None and p["clear_fraction"] >= min_clear]
    for p in out:
        p["status"] = "cloudy"
        p["smoothed"] = None
    for i in usable:
        out[i]["status"] = "ok"

    # Haze: drop > HAZE_DROP vs the previous usable scene that recovers by at least half of that next scene
    for k in range(1, len(usable) - 1):
        prev_v, v, next_v = (out[usable[k + j]]["ndvi"] for j in (-1, 0, 1))
        if prev_v - v > HAZE_DROP and next_v - v > HAZE_DROP / 2:
            out[usable[k]]["status"] = "haze"

    good = [i for i in usable if out[i]["status"] == "ok"]
    for k, i in enumerate(good):
        window = [out[good[j]]["ndvi"] for j in range(max(0, k - 1), min(len(good), k + 2))]
        out[i]["smoothed"] = round(median(window), 3)
    return out


def summarize(series: list[dict], today: date) -> dict:
    """Latest clear value, data age and recent trend from a cleaned series."""
    good = [p for p in series if p["status"] == "ok"]
    summary = {
        "scenes_found": len(series),
        "scenes_clear": len(good),
        "scenes_haze": sum(p["status"] == "haze" for p in series),
        "latest": None,
        "data_age_days": None,
        "trend_per_10d": None,
    }
    if not good:
        return summary
    last = good[-1]
    summary["latest"] = {"date": last["date"], "value": last["ndvi"], "smoothed": last["smoothed"]}
    summary["data_age_days"] = (today - date.fromisoformat(last["date"])).days

    # Trend between the last clear scene and the most recent clear scene at least 5 days before it
    last_d = date.fromisoformat(last["date"])
    for p in reversed(good[:-1]):
        gap = (last_d - date.fromisoformat(p["date"])).days
        if gap >= 5:
            summary["trend_per_10d"] = round((last["smoothed"] - p["smoothed"]) / gap * 10, 3)
            break
    return summary
