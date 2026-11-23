"""Season Replay: day-by-day simulation of the app's advice vs a habit schedule, and the /api/replay endpoint."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import main, replay
from app.main import app
from app.waterbalance import simulate_season

SOWN = date(2025, 11, 15)
POLY = {"type": "Polygon", "coordinates": [[[73.246148, 31.330334], [73.247615, 31.331113],
                                            [73.247826, 31.3307], [73.246423, 31.32983], [73.246148, 31.330334]]]}


def weather(n, et0=3.0, rain=None):
    rain = rain or {}
    return [{"date": (SOWN + timedelta(days=i)).isoformat(), "et0": et0, "rain": rain.get(i, 0.0),
             "tmax": 20, "tmin": 8, "is_forecast": False} for i in range(n)]


def test_app_irrigates_only_when_deficit_reaches_raw():
    r = simulate_season(weather(60), "wheat", SOWN, "loam", "app")
    assert r["n_irrigations"] >= 1 and r["stress_days"] == 0
    for e in r["irrigations"]:
        assert e["deficit_mm"] >= r["raw_mm"]


def test_fixed_schedule_irrigates_every_n_days_whatever_the_soil():
    r = simulate_season(weather(60, et0=1.0), "wheat", SOWN, "loam", "fixed", every_days=10)
    assert r["n_irrigations"] == 5  # days 10, 20, 30, 40, 50
    assert r["lost_mm"] > 0  # cool weather: most of each 75 mm drains below the roots


def test_rain_delays_the_app_but_not_the_habit():
    dry = simulate_season(weather(90), "wheat", SOWN, "loam", "app")
    wet = simulate_season(weather(90, rain={20: 40, 45: 40, 70: 40}), "wheat", SOWN, "loam", "app")
    assert wet["n_irrigations"] < dry["n_irrigations"]
    habit = simulate_season(weather(90, rain={20: 40, 45: 40, 70: 40}), "wheat", SOWN, "loam", "fixed", every_days=10)
    assert habit["n_irrigations"] == 8


def test_too_long_habit_interval_shows_stress_days():
    r = simulate_season(weather(90, et0=5.0), "wheat", SOWN, "loam", "fixed", every_days=30)
    assert r["stress_days"] > 0


def fake_ndvi(polygon, days_back, today, **kw):
    pts = []
    for i, v in enumerate([0.2, 0.3, 0.45, 0.6, 0.7, 0.55, 0.72]):
        d = (SOWN + timedelta(days=10 + 12 * i)).isoformat()
        pts.append({"date": d, "ndvi": v, "clear_fraction": 1.0, "status": "ok", "smoothed": v})
    return {"series": pts, "summary": {}, "field_id": "x", "_latest_array": None, "_latest_meta": None}


def fake_weather(lat, lon, past_days, today):
    return [{"date": (today - timedelta(days=past_days - i)).isoformat(), "et0": 3.0, "rain": 0.0,
             "tmax": 20, "tmin": 8, "is_forecast": False} for i in range(past_days + 7)]


@pytest.fixture
def fakes(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "daily_cache", main.DailyCache(tmp_path / "cache"))  # never touch the real cache
    monkeypatch.setattr(replay, "ndvi_series", fake_ndvi)
    monkeypatch.setattr(replay, "fetch_daily", fake_weather)


def test_replay_summary_and_weeks(fakes):
    r = replay.replay_season(POLY, "wheat", SOWN, "loam", SOWN + timedelta(days=99), 10, 75)
    s = r["summary"]
    assert r["days"] == 100 and len(r["daily"]) == 100
    assert s["fixed_irrigations"] == 9 and s["app_irrigations"] < s["fixed_irrigations"]
    assert s["saved_mm"] == s["fixed_water_mm"] - s["app_water_mm"] and s["saved_m3"] > 0
    assert s["saved_irrigations"] == s["fixed_irrigations"] - s["app_irrigations"]
    # 1 cusec tubewell = 102 m3 per hour
    assert s["saved_pump_hours"] == pytest.approx(s["saved_m3"] / r["settings"]["pump_m3_per_hour"], abs=0.1)
    assert len(r["weeks"]) == 15
    # The 0.70 -> 0.55 drop (scene 6, day 70) is warned in the week it was seen, not before
    warned = [w for w in r["weeks"] if w["vigour_falling"]]
    assert len(warned) == 1 and warned[0]["start"] <= (SOWN + timedelta(days=70)).isoformat() <= warned[0]["end"]


def test_replay_never_sees_future_images(fakes):
    r = replay.replay_season(POLY, "wheat", SOWN, "loam", SOWN + timedelta(days=99), 10, 75)
    for w in r["weeks"]:
        assert w["ndvi_date"] is None or w["ndvi_date"] <= w["end"]


def test_replay_clipped_to_season_length(fakes):
    r = replay.replay_season(POLY, "wheat", SOWN, "loam", SOWN + timedelta(days=400), 10, 75)
    assert r["days"] <= 160


def test_endpoint_uses_typical_interval_for_the_crop(fakes, monkeypatch):
    monkeypatch.setattr(main, "today_pk", lambda: date(2026, 4, 30))
    body = {"polygon": POLY, "crop": "wheat", "sowing_date": SOWN.isoformat()}
    r = TestClient(app).post("/api/replay", json=body)
    assert r.json()["settings"]["every_days"] == 21


def test_endpoint(fakes, monkeypatch):
    monkeypatch.setattr(main, "today_pk", lambda: date(2026, 4, 30))
    body = {"polygon": POLY, "crop": "wheat", "sowing_date": SOWN.isoformat(), "every_days": 12}
    r = TestClient(app).post("/api/replay", json=body)
    assert r.status_code == 200 and r.json()["settings"]["every_days"] == 12
    bad = TestClient(app).post("/api/replay", json=body | {"sowing_date": "2026-05-01"})
    assert bad.status_code == 422
    assert TestClient(app).post("/api/replay", json=body | {"every_days": 2}).status_code == 422
