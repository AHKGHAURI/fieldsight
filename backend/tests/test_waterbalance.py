from datetime import date, timedelta

import pytest

from app.waterbalance import WaterBalanceError, effective_rain, kc_for, run_balance
from app.weather import _parse

TODAY = date(2026, 11, 20)
SOWN = TODAY - timedelta(days=60)  # wheat at 60 days: mid-season, Kc 1.15


def days(n_past, n_forecast, et0=7.0, rain=None):
    """Weather rows from TODAY - n_past to TODAY + n_forecast - 1. rain: {offset_from_today: mm}."""
    rain = rain or {}
    out = []
    for off in range(-n_past, n_forecast):
        d = TODAY + timedelta(days=off)
        out.append({"date": d.isoformat(), "et0": et0, "rain": rain.get(off, 0.0),
                    "is_forecast": d >= TODAY})
    return out


def wheat(rows, **kw):
    return run_balance(rows, "wheat", SOWN, "loam", TODAY, **kw)


def test_loam_wheat_bucket_size():
    r = wheat(days(1, 1))
    assert r["taw_mm"] == 120.0 and r["raw_mm"] == 60.0  # 150 mm/m x 0.8 m, p = 0.5


def test_hot_dry_week_triggers_irrigation():
    # ETc = 1.15 x 7 = 8.05 mm/day. After 5 past days: 40.25; today 48.3; +1: 56.35; +2: 64.4 >= 60
    r = wheat(days(5, 7))
    assert r["depletion_now_mm"] == 40.2
    assert r["irrigate_now"] is False
    assert r["irrigate_by"] == (TODAY + timedelta(days=2)).isoformat()
    assert r["days_until_irrigation"] == 2
    assert r["suggested_depth_mm"] == 65  # 64.4 rounded to 5 mm


def test_cool_week_needs_no_irrigation():
    r = wheat(days(5, 7, et0=1.5))  # winter values: 1.7 mm/day
    assert r["irrigate_by"] is None and r["days_until_irrigation"] is None


def test_20mm_rain_resets_small_depletion():
    # 20 mm rain (16 mm effective) covers the same day's 8.05 mm use -> bucket stays full
    # (a dry day before it would leave 8.05 + 8.05 - 16 = 0.1 mm, also checked)
    r = wheat(days(3, 1, rain={-3: 20.0}))
    assert r["daily"][0]["depletion_mm"] == 0.0
    r2 = wheat(days(3, 1, rain={-2: 20.0}))
    assert r2["daily"][1]["depletion_mm"] == 0.1


def test_20mm_rain_reduces_large_depletion_by_16mm():
    dry = wheat(days(6, 1))
    wet = wheat(days(6, 1, rain={-1: 20.0}))
    assert dry["depletion_now_mm"] - wet["depletion_now_mm"] == pytest.approx(16.0, abs=0.1)


def test_light_shower_is_ignored():
    assert effective_rain(4.9) == 0.0 and effective_rain(5.0) == 4.0
    assert wheat(days(3, 1, rain={-1: 4.0}))["depletion_now_mm"] == wheat(days(3, 1))["depletion_now_mm"]


def test_already_beyond_raw_means_irrigate_now():
    r = wheat(days(9, 3))  # 9 x 8.05 = 72.5 > 60 before today
    assert r["irrigate_now"] is True
    assert r["irrigate_by"] == TODAY.isoformat() and r["days_until_irrigation"] == 0


def test_i_irrigated_resets_bucket():
    yesterday = (TODAY - timedelta(days=1)).isoformat()
    r = wheat(days(9, 3), irrigations=[{"date": yesterday, "depth_mm": None}])
    assert r["depletion_now_mm"] == 0.0 and r["irrigate_now"] is False


def test_partial_irrigation_depth_is_subtracted():
    yesterday = (TODAY - timedelta(days=1)).isoformat()
    r = wheat(days(9, 1), irrigations=[{"date": yesterday, "depth_mm": 30}])
    assert r["depletion_now_mm"] == pytest.approx(9 * 8.05 - 30, abs=0.1)


def test_depletion_never_exceeds_taw():
    r = wheat(days(40, 1, et0=8.0))
    assert max(row["depletion_mm"] for row in r["daily"]) == r["taw_mm"]


def test_days_before_sowing_are_ignored():
    r = run_balance(days(10, 1), "wheat", TODAY - timedelta(days=2), "loam", TODAY)
    assert [row["das"] for row in r["daily"]] == [0, 1, 2]


@pytest.mark.parametrize("das, kc, stage", [(0, 0.40, 0), (19, 0.40, 0), (20, 0.75, 1),
                                            (104, 1.15, 2), (105, 0.40, 3), (300, 0.40, 3)])
def test_kc_stage_boundaries(das, kc, stage):
    assert kc_for("wheat", das) == (kc, stage)


def test_stage_and_season_reporting():
    r = wheat(days(1, 1))
    assert r["days_after_sowing"] == 60 and r["stage"] == "mid-season" and r["beyond_season"] is False


def test_unknown_crop_rejected():
    with pytest.raises(WaterBalanceError):
        run_balance(days(1, 1), "banana", SOWN, "loam", TODAY)


def test_weather_parse_fills_gaps():
    rows = _parse({"daily": {"time": ["2026-11-01", "2026-11-02"],
                             "et0_fao_evapotranspiration": [2.0, None], "precipitation_sum": [None, 3.0],
                             "temperature_2m_max": [25, 26], "temperature_2m_min": [12, 13]}})
    assert rows[1]["et0"] == 2.0 and rows[1]["et0_filled"] is True
    assert rows[0]["rain"] == 0.0


def test_irrigated_today_clears_irrigate_now():
    """'I irrigated' pressed today (today counts as forecast) must refill the soil right away."""
    rows = days(14, 7)
    assert wheat(rows)["irrigate_now"] is True
    r = wheat(rows, irrigations=[{"date": TODAY.isoformat(), "depth_mm": None}])
    assert r["irrigate_now"] is False
    assert r["depletion_now_mm"] < r["raw_mm"]
    assert r["irrigate_by"] != TODAY.isoformat()
