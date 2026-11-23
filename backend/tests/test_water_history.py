"""Irrigation history: the soil-water model must not invent a dry field it knows nothing about."""
from datetime import date, timedelta

from app import water

TODAY = date(2026, 11, 20)
POLY = {"type": "Polygon", "coordinates": [[[73.19, 31.29], [73.2, 31.29], [73.2, 31.3], [73.19, 31.29]]]}


def fake_weather(lat, lon, past_days, today):
    out = []
    for off in range(-past_days, 7):
        d = today + timedelta(days=off)
        out.append({"date": d.isoformat(), "et0": 4.0, "rain": 0.0, "tmax": 25, "tmin": 10,
                    "is_forecast": d >= today})
    return out


def run(monkeypatch, sown_days_ago, irrigations):
    monkeypatch.setattr(water, "fetch_daily", fake_weather)
    out = water.weather_and_balance(POLY, TODAY, "wheat", TODAY - timedelta(days=sown_days_ago), "loam", irrigations)
    return out["water_balance"]["start"]["history_unknown"]


def test_old_sowing_without_any_logged_irrigation_is_unknown(monkeypatch):
    assert run(monkeypatch, 40, []) is True


def test_young_crop_still_trusted(monkeypatch):
    assert run(monkeypatch, 5, []) is False  # soil full at sowing, not yet run dry


def test_logged_irrigation_makes_history_known(monkeypatch):
    last = (TODAY - timedelta(days=6)).isoformat()
    assert run(monkeypatch, 40, [{"date": last, "depth_mm": None}]) is False


def test_irrigation_before_sowing_does_not_count(monkeypatch):
    before = (TODAY - timedelta(days=45)).isoformat()
    assert run(monkeypatch, 40, [{"date": before, "depth_mm": None}]) is True
