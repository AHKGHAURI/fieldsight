import io

import numpy as np
import pytest
from PIL import Image

from app.overlay import render_png, to_lonlat
from app.zones import ZONE_NORMAL, ZONE_STRONG, ZONE_WEAK, analyze_zones, describe_location, zone_map

# A 10 m UTM grid near Faisalabad (zone 43N), like a real scene window
CRS = "EPSG:32643"
TRANSFORM = (10.0, 0.0, 328590.0, 0.0, -10.0, 3464340.0)  # top-left = 73.199 E, 31.3008 N


def field(n=20, value=0.6, noise=0.0, seed=0):
    rng = np.random.default_rng(seed)
    return (value + rng.normal(0, noise, (n, n))).astype("float32")


def test_uniform_field_has_no_weak_zone():
    z = analyze_zones(field(noise=0.01))
    assert z["available"] and z["weak_zone"] is None


def test_weak_north_west_corner_detected():
    a = field(noise=0.01)
    a[:8, :8] = 0.35  # 64 / 400 = 16 % of the field, 0.25 below the rest
    z = analyze_zones(a)
    wz = z["weak_zone"]
    assert wz["location"] == "north-west"
    assert wz["share_pct"] == pytest.approx(16.0, abs=0.5)
    assert wz["gap_vs_rest"] == pytest.approx(0.25, abs=0.02)


@pytest.mark.parametrize("rows, cols, expected", [
    (slice(14, 20), slice(0, 20), "south"), (slice(0, 20), slice(15, 20), "east"),
    (slice(8, 12), slice(8, 12), "centre"),
])
def test_locations(rows, cols, expected):
    valid = np.ones((20, 20), bool)
    mask = np.zeros((20, 20), bool)
    mask[rows, cols] = True
    assert describe_location(mask, valid) == expected


def test_scattered_weak_pixels():
    valid = np.ones((20, 20), bool)
    mask = np.zeros((20, 20), bool)
    mask[::4, ::4] = True  # evenly spread over the whole field
    assert describe_location(mask, valid) == "scattered"


def test_small_difference_is_not_a_weak_zone():
    a = field(noise=0.01)
    a[:10, :] = 0.55  # only 0.05 lower: below the 0.1 "meaningful" gap
    assert analyze_zones(a)["weak_zone"] is None


def test_large_weak_share_can_exceed_25_percent():
    # The PDF's rule R3 needs > 25 %; a percentile split could never report that
    a = field(noise=0.01)
    a[:, :8] = 0.3  # 40 % of the field
    assert analyze_zones(a)["weak_zone"]["share_pct"] == pytest.approx(40.0, abs=0.5)


def test_too_few_pixels_or_no_image():
    tiny = np.full((3, 3), 0.5, dtype="float32")
    assert analyze_zones(tiny)["available"] is False
    assert analyze_zones(None)["available"] is False


def test_zone_map_percentiles_and_nodata():
    a = np.linspace(0, 1, 100, dtype="float32").reshape(10, 10)
    a[0, 0] = np.nan
    z = zone_map(a)
    assert z[0, 0] == 0
    assert (z == ZONE_WEAK).sum() == pytest.approx(20, abs=1)
    assert (z == ZONE_STRONG).sum() == pytest.approx(20, abs=1)
    assert (z == ZONE_NORMAL).sum() == pytest.approx(59, abs=2)


def test_reprojection_bounds_are_in_punjab_and_keep_nodata():
    a = field()
    a[0, 0] = np.nan
    ll, (w, s, e, n) = to_lonlat(a, CRS, TRANSFORM)
    assert 73.0 < w < e < 73.3 and 31.2 < s < n < 31.4
    assert (e - w) * 95_000 == pytest.approx(200, rel=0.1)   # ~200 m wide
    assert (n - s) * 111_000 == pytest.approx(200, rel=0.1)  # ~200 m tall
    assert np.isnan(ll).any() and not np.isnan(ll).all()


@pytest.mark.parametrize("mode", ["ndvi", "zones"])
def test_png_is_transparent_outside_field(mode):
    a = field(noise=0.05)
    a[:5, :] = np.nan  # outside polygon / cloud
    png, bounds = render_png(a, CRS, TRANSFORM, mode=mode)
    img = np.asarray(Image.open(io.BytesIO(png)))
    assert img.shape[2] == 4
    assert img[0, :, 3].max() == 0          # top rows (no data) fully transparent
    assert img[-1, :, 3].max() == 230       # field pixels visible
    assert len(bounds) == 4


def _colours(png):
    img = np.asarray(Image.open(io.BytesIO(png)))
    seen = img[img[..., 3] > 0][:, :3]
    return {tuple(int(c) for c in px) for px in seen}


def test_standard_palette_is_the_default_and_red_yellow_green():
    a = field(noise=0.01)
    a[:8, :8] = 0.1  # a clearly weaker corner
    default, _ = render_png(a, CRS, TRANSFORM, mode="zones")
    standard, _ = render_png(a, CRS, TRANSFORM, mode="zones", palette="standard")
    assert default == standard
    assert (215, 48, 39) in _colours(standard)       # weaker = red


def test_colorblind_palette_avoids_red_and_green():
    a = field(noise=0.01)
    a[:8, :8] = 0.1
    zones, _ = render_png(a, CRS, TRANSFORM, mode="zones", palette="colorblind")
    seen = _colours(zones)
    assert (179, 88, 6) in seen                      # weaker = brown-orange
    assert (215, 48, 39) not in seen and (26, 152, 80) not in seen
    low, _ = render_png(np.full((20, 20), 0.0, "float32"), CRS, TRANSFORM, palette="colorblind")
    assert _colours(low) == {(255, 255, 229)}        # bare soil = palest end of the one-hue scale
