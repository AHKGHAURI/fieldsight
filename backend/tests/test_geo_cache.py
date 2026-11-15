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
