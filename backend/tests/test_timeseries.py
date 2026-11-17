from datetime import date

from app.timeseries import clean_series, summarize


def pt(d, v, clear=1.0):
    return {"date": d, "ndvi": v, "clear_fraction": clear}


def test_haze_dip_is_flagged_and_excluded_from_smoothing():
    # Real pattern from the Day-1 test field: Sep 18 dropped 0.647 -> 0.390 then recovered to 0.609
    s = clean_series([pt("2026-09-11", 0.589), pt("2026-09-16", 0.647), pt("2026-09-18", 0.390),
                      pt("2026-09-21", 0.609), pt("2026-09-26", 0.610)], min_clear=0.3)
    assert [p["status"] for p in s] == ["ok", "ok", "haze", "ok", "ok"]
    assert s[2]["smoothed"] is None
    assert s[1]["smoothed"] == 0.609  # median(0.589, 0.647, 0.609): haze value ignored


def test_real_decline_is_not_flagged():
    # A drop that does not recover is real stress (or harvest), never hidden as haze
    s = clean_series([pt("2026-10-01", 0.7), pt("2026-10-06", 0.45), pt("2026-10-11", 0.44)], 0.3)
    assert all(p["status"] == "ok" for p in s)


def test_cloudy_scenes_are_marked():
    s = clean_series([pt("2026-10-01", 0.6), pt("2026-10-06", None, 0.0), pt("2026-10-11", 0.5, 0.2)], 0.3)
    assert [p["status"] for p in s] == ["ok", "cloudy", "cloudy"]


def test_summary_age_and_trend():
    s = clean_series([pt("2026-10-01", 0.40), pt("2026-10-11", 0.50), pt("2026-10-13", 0.52)], 0.3)
    out = summarize(s, today=date(2026, 10, 16))
    assert out["scenes_clear"] == 3
    assert out["latest"]["date"] == "2026-10-13"
    assert out["data_age_days"] == 3
    # last smoothed (median 0.50,0.52 -> 0.51) vs 2026-10-01 smoothed (median 0.40,0.50 -> 0.45): 12 days apart
    assert out["trend_per_10d"] == round((0.51 - 0.45) / 12 * 10, 3)


def test_summary_without_clear_scenes():
    out = summarize(clean_series([pt("2026-10-01", None, 0.0)], 0.3), today=date(2026, 10, 5))
    assert out["latest"] is None and out["scenes_clear"] == 0
