from types import SimpleNamespace

import numpy as np
import pytest

from app.cache import DailyCache, SceneCache, SearchCache
from app.geo import FieldGeometryError, area_m2, field_id, normalize_polygon
from app.satellite import _scale_offset

SQUARE = {"type": "Polygon", "coordinates": [[[73.199, 31.299], [73.201, 31.299], [73.201, 31.3008],
                                               [73.199, 31.3008]]]}  # deliberately not closed


def test_normalize_closes_ring_and_is_stable():
    p = normalize_polygon(SQUARE)
    assert p["coordinates"][0][0] == p["coordinates"][0][-1]
    assert field_id(p) == field_id(normalize_polygon(p))


def test_area_matches_hand_calculation():
    # 0.002 deg lon x 0.0018 deg lat at 31.3 N ~ 190.3 m x 199.6 m ~ 37,980 m2
    assert area_m2(normalize_polygon(SQUARE)) == pytest.approx(37_980, rel=0.01)


@pytest.mark.parametrize("bad", [
    {"type": "Point", "coordinates": [73, 31]},
    {"type": "Polygon", "coordinates": [[[73, 31], [73.1, 31]]]},
    {"type": "Polygon", "coordinates": [[[200, 31], [201, 31], [201, 32], [200, 31]]]},
    {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]]},  # bow-tie
    {"type": "Polygon", "coordinates": [[[31.299, 73.199], [31.299, 73.201], [31.3008, 73.201],
                                         [31.299, 73.199]]]},  # [lat, lon] by mistake
])
def test_invalid_polygons_rejected(bad):
    with pytest.raises(FieldGeometryError):
        normalize_polygon(bad)


def test_scene_cache_roundtrip(tmp_path):
    c = SceneCache(tmp_path)
    arr = np.array([[0.5, np.nan]], dtype="float32")
    c.put("f1", "s1", {"ndvi": 0.5}, arr)
    meta, back = c.get("f1", "s1")
    assert meta == {"ndvi": 0.5}
    assert np.allclose(back, arr, equal_nan=True)
    c.put("f1", "cloudy", {"ndvi": None}, None)
    assert c.get("f1", "cloudy") == ({"ndvi": None}, None)
    assert c.get("f1", "missing") is None


def test_daily_cache_roundtrip(tmp_path):
    c = DailyCache(tmp_path)
    c.put("k", {"a": 1})
    assert c.get("k") == {"a": 1} and c.get("nope") is None


def test_search_cache_expires(tmp_path):
    c = SearchCache(tmp_path, ttl_s=3600)
    c.put("k", [{"id": "s1"}], now=1000.0)
    assert c.get("k", now=1000.0 + 3599) == [{"id": "s1"}]
    assert c.get("k", now=1000.0 + 3601) is None  # stale: search the catalogue again


def _item(offset_applied):
    props = {"earthsearch:boa_offset_applied": True} if offset_applied else {}
    asset = SimpleNamespace(extra_fields={"raster:bands": [{"scale": 0.0001, "offset": -0.1}]})
    return SimpleNamespace(properties=props), asset


def test_offset_used_from_metadata():
    item, asset = _item(False)
    assert _scale_offset(item, asset) == (0.0001, -0.1)


def test_offset_not_applied_twice():
    # Old 'sentinel-2-l2a' items: pixels already corrected, metadata still says -0.1 -> must use 0
    item, asset = _item(True)
    assert _scale_offset(item, asset) == (0.0001, 0.0)


def test_prune_removes_old_entries_by_kind_and_keeps_the_rest(tmp_path):
    import os
    from app.cache import DAY, prune
    now = 1_000_000_000.0

    def make(rel, age_days):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x")
        os.utime(p, (now - age_days * DAY, now - age_days * DAY))
        return p

    old_daily, new_daily = make("daily/a.json", 8), make("daily/b.json", 1)
    old_weather = make("weather/w.json", 3)
    tts_kept, tts_old = make("tts/v.wav", 20), make("tts/old.wav", 31)
    stale_field = [make("scenes/f1/s1.npz", 500), make("scenes/f1/s2.npz", 401)]
    live_field = [make("scenes/f2/s1.npz", 500), make("scenes/f2/s2.npz", 10)]  # one recent scene keeps them all
    tmp_old, key = make("daily/x.tmp", 2), make("signing.key", 900)

    removed = prune(tmp_path, now=now)
    assert not old_daily.exists() and new_daily.exists() and not old_weather.exists()
    assert tts_kept.exists() and not tts_old.exists()
    assert not any(p.exists() for p in stale_field) and not (tmp_path / "scenes/f1").exists()
    assert all(p.exists() for p in live_field)
    assert not tmp_old.exists() and key.exists()
    assert removed["scenes"] == 2 and removed["tts"] == 1


def test_past_season_weather_goes_to_the_long_lived_cache(tmp_path, monkeypatch):
    """Season Replay of a past season: observed weather never changes, so it is kept for weeks, not an hour."""
    from datetime import date

    from app import config, weather

    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(weather, "today_pk", lambda: date(2026, 11, 24))
    calls = []

    def fake_request(lat, lon, past_days, today):
        calls.append(today)
        return [{"date": today.isoformat(), "et0": 3.0, "rain": 0.0, "tmax": 20, "tmin": 8}]

    monkeypatch.setattr(weather, "_request", fake_request)
    weather.fetch_daily(31.3, 73.2, 140, today=date(2026, 4, 21))   # last season: all observed
    weather.fetch_daily(31.3, 73.2, 140, today=date(2026, 4, 21))
    assert len(calls) == 1
    assert list((tmp_path / "weather_past").iterdir()) and not (tmp_path / "weather").exists()
    weather.fetch_daily(31.3, 73.2, 14, today=date(2026, 11, 24))   # current: includes forecasts
    assert list((tmp_path / "weather").iterdir())
