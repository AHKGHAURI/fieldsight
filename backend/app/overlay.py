"""Map overlays: NDVI or zone image reprojected to latitude/longitude, as a transparent PNG.

Leaflet's ImageOverlay stretches a picture between two lat/lon corners, so the satellite's UTM grid
(rotated ~1 degree in Punjab) is reprojected to EPSG:4326 first, keeping the 10 m pixels as blocks.
"""
import io

import numpy as np
from affine import Affine
from PIL import Image
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject

from .zones import ZONE_NORMAL, ZONE_STRONG, ZONE_WEAK, zone_map

# Absolute NDVI colour scale so different dates are comparable (legend in the frontend)
NDVI_STOPS = [  # (ndvi, (r, g, b))
    (0.0, (165, 0, 38)), (0.2, (244, 109, 67)), (0.35, (254, 224, 139)),
    (0.5, (217, 239, 139)), (0.65, (102, 189, 99)), (0.8, (0, 104, 55)),
]
ZONE_COLOURS = {ZONE_WEAK: (215, 48, 39), ZONE_NORMAL: (254, 224, 139), ZONE_STRONG: (26, 152, 80)}
DST_CRS = CRS.from_epsg(4326)


def to_lonlat(ndvi: np.ndarray, src_crs: str, src_transform) -> tuple[np.ndarray, tuple]:
    """Reproject a NaN-masked array to EPSG:4326. Returns (array, (west, south, east, north))."""
    h, w = ndvi.shape
    src_t = src_transform if isinstance(src_transform, Affine) else Affine(*src_transform[:6])
    west, north = src_t * (0, 0)
    east, south = src_t * (w, h)
    dst_t, dw, dh = calculate_default_transform(src_crs, DST_CRS, w, h,
                                                left=west, bottom=south, right=east, top=north)
    out = np.full((dh, dw), np.nan, dtype="float32")
    reproject(ndvi.astype("float32"), out, src_transform=src_t, src_crs=src_crs, src_nodata=np.nan,
              dst_transform=dst_t, dst_crs=DST_CRS, dst_nodata=np.nan, resampling=Resampling.nearest)
    w_, n_ = dst_t * (0, 0)
    e_, s_ = dst_t * (dw, dh)
    return out, (round(w_, 7), round(s_, 7), round(e_, 7), round(n_, 7))


def ndvi_rgba(ndvi: np.ndarray) -> np.ndarray:
    xs = [s[0] for s in NDVI_STOPS]
    rgba = np.zeros(ndvi.shape + (4,), dtype="uint8")
    v = np.nan_to_num(ndvi, nan=0.0)
    for ch in range(3):
        rgba[..., ch] = np.interp(v, xs, [s[1][ch] for s in NDVI_STOPS]).astype("uint8")
    rgba[..., 3] = np.where(np.isnan(ndvi), 0, 230)
    return rgba


def render_png(ndvi: np.ndarray, src_crs: str, src_transform, mode: str = "ndvi") -> tuple[bytes, tuple]:
    """PNG bytes + (west, south, east, north). mode: 'ndvi' (colour scale) or 'zones' (3 classes)."""
    # Zones are computed on the original pixels, then reprojected as classes
    if mode == "zones":
        zones = zone_map(ndvi).astype("float32")
        zones[zones == 0] = np.nan
        ll, bounds = to_lonlat(zones, src_crs, src_transform)
        rgba = np.zeros(ll.shape + (4,), dtype="uint8")
        for z, colour in ZONE_COLOURS.items():
            rgba[ll == z, :3] = colour
            rgba[ll == z, 3] = 230
    else:
        ll, bounds = to_lonlat(ndvi, src_crs, src_transform)
        rgba = ndvi_rgba(ll)
    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, format="PNG", optimize=True)
    return buf.getvalue(), bounds
