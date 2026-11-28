"""/api/analyze end to end, offline: only the two internet calls are faked (Sentinel-2 search + scene reads,
and the Open-Meteo daily rows). Everything else is the real code: NDVI cleaning, zones, water balance,
rules, template advice, caching and the response the app reads."""
from datetime import date, timedelta
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import config, main, satellite, water
from app.clock import today_pk
from app.satellite import SceneResult
from app.weather import WeatherError

POLYGON = {"type": "Polygon", "coordinates": [[[73.045778, 31.385372], [73.044662, 31.386214],
                                               [73.043633, 31.385189], [73.04462, 31.38431],
                                               [73.045778, 31.385372]]]}
TRANSFORM = (10.0, 0.0, 328590.0, 0.0, -10.0, 3464340.0)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Own cache folders, and no LLM (template wording only)."""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(main, "daily_cache", main.DailyCache(tmp_path / "cache"))
    monkeypatch.setattr(main, "scene_cache", main.SceneCache(tmp_path / "cache"))
    monkeypatch.setattr(main, "llm_providers", lambda: [])


def fake_satellite(monkeypatch, values, fail=()):
    """One scene every 5 days ending yesterday, field mean NDVI from `values`; ids in `fail` cannot be read."""
    today = today_pk()
    days = [today - timedelta(days=5 * i + 1) for i in range(len(values))][::-1]
    items = [SimpleNamespace(id=f"S2_{d:%Y%m%d}") for d in days]
    by_id = {it.id: (d, v) for it, d, v in zip(items, days, values)}
    reads = []

    def read(item, polygon):
        reads.append(item.id)
        if item.id in fail:
            return None
        d, v = by_id[item.id]
        arr = np.full((12, 12), v, dtype="float32")
        arr[:4, :4] = v - 0.25  # a weaker corner, so zones have something to find
        res = SceneResult(scene_id=item.id, date=d.isoformat(), cloud_cover=5.0, n_pixels=144, clear_fraction=1.0,
                          ndvi=float(arr.mean()), crs="EPSG:32643", transform=TRANSFORM,
                          bounds_lonlat=(73.0436, 31.3843, 73.0458, 31.3862))
        return res, arr

    monkeypatch.setattr(satellite, "search_scenes", lambda *a, **k: (items, False))
    monkeypatch.setattr(satellite, "_read_with_retry", read)
    return reads


def fake_weather(monkeypatch, et0=6.0, rain=0.0):
    def fetch(lat, lon, past_days, today=None):
        today = today or today_pk()
        start = today - timedelta(days=past_days)
        return [{"date": (start + timedelta(days=i)).isoformat(), "et0": et0, "rain": rain, "tmax": 28.0, "tmin": 12.0,
                 "is_forecast": (start + timedelta(days=i)) >= today}
                for i in range(past_days + config.WEATHER_FORECAST_DAYS)]
    monkeypatch.setattr(water, "fetch_daily", fetch)


def analyze(**body):
    sowing = (today_pk() - timedelta(days=40)).isoformat()
    payload = {"polygon": POLYGON, "crop": "wheat", "sowing_date": sowing, "soil": "loam", "use_llm": False} | body
    return TestClient(main.app).post("/api/analyze", json=payload)


def test_full_analysis_returns_everything_the_dashboard_reads(monkeypatch):
    fake_satellite(monkeypatch, [0.3, 0.35, 0.42, 0.5, 0.55])
    fake_weather(monkeypatch)
    r = analyze()
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("green", "yellow", "red") and body["confidence"] in ("high", "medium", "low")
    for lang in ("ur", "roman_ur", "en"):
        assert body["advice"][lang]["text"] and body["advice"][lang]["sig"]  # signed for the voice
    assert len(body["ndvi"]["series"]) == 5 and body["ndvi"]["summary"]["latest"]
    assert body["zones"]["overlay"]["ndvi_url"].startswith("/api/ndvi-image?field_id=")
    assert body["water_balance"]["daily"] and body["weather"]["daily"]
    assert body["facts"]["days_after_sowing"] == 40
    assert body["errors"] == {} and body["cached"] is False
    assert "_latest_array" not in body["ndvi"]  # internal numpy data never leaks into JSON


def test_second_identical_request_is_served_from_the_daily_cache(monkeypatch):
    reads = fake_satellite(monkeypatch, [0.3, 0.4, 0.5])
    fake_weather(monkeypatch)
    first = analyze().json()
    n_reads = len(reads)
    second = analyze().json()
    assert second["cached"] is True and len(reads) == n_reads
    assert second["status"] == first["status"] and second["advice"]["ur"]["sig"]


def test_map_image_works_after_analysis(monkeypatch):
    fake_satellite(monkeypatch, [0.4, 0.5])
    fake_weather(monkeypatch)
    url = analyze().json()["zones"]["overlay"]["zones_url"]
    r = TestClient(main.app).get(url)
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"


def test_weather_down_still_gives_satellite_advice_and_is_not_cached(monkeypatch):
    fake_satellite(monkeypatch, [0.4, 0.45, 0.5])

    def down(*a, **k):
        raise WeatherError("Open-Meteo timed out")
    monkeypatch.setattr(water, "fetch_daily", down)
    body = analyze().json()
    assert body["water_balance"] is None and body["ndvi"]["series"]
    assert body["errors"] == {"weather": "unavailable"}  # no internal error text sent to the app
    fake_weather(monkeypatch)
    assert analyze().json()["cached"] is False  # the incomplete answer was not frozen for the day


def test_both_sources_down_is_503(monkeypatch):
    monkeypatch.setattr(satellite, "search_scenes", lambda *a, **k: (_ for _ in ()).throw(satellite.SatelliteError("x")))

    def down(*a, **k):
        raise WeatherError("x")
    monkeypatch.setattr(water, "fetch_daily", down)
    r = analyze()
    assert r.status_code == 503


def test_a_failed_scene_read_is_not_cached_for_the_day(monkeypatch):
    fake_satellite(monkeypatch, [0.3, 0.4, 0.5], fail={f"S2_{today_pk() - timedelta(days=1):%Y%m%d}"})
    fake_weather(monkeypatch)
    assert analyze().json()["ndvi"]["timing"]["scenes_failed"]
    assert analyze().json()["cached"] is False


@pytest.mark.parametrize("body,detail", [
    ({"sowing_date": (date.today() + timedelta(days=30)).isoformat()}, "Sowing date"),
    ({"as_of_date": (date.today() + timedelta(days=30)).isoformat()}, "future"),
])
def test_impossible_dates_are_refused(monkeypatch, body, detail):
    r = analyze(**body)
    assert r.status_code == 422 and detail in r.json()["detail"]


def test_waits_for_a_free_slot_then_reports_busy(monkeypatch):
    # All slots taken (e.g. by other farmers' analyses): a new one waits, then gets 503 with Retry-After
    import threading
    fake_satellite(monkeypatch, [0.4, 0.5])
    fake_weather(monkeypatch)
    slots = threading.BoundedSemaphore(1)
    slots.acquire()
    monkeypatch.setattr(main, "analysis_slots", slots)
    monkeypatch.setattr(config, "ANALYSIS_QUEUE_TIMEOUT_S", 0.2)
    r = analyze()
    assert r.status_code == 503 and r.headers["retry-after"] == "30"
    slots.release()
    assert analyze().status_code == 200
