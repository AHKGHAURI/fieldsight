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

# Two palettes, chosen by the user in the app's settings. The frontend legends (index.css .legend)
# use the same colours.
#   standard:   red -> yellow -> green, the familiar crop-health scale (the default).
#   colorblind: for red-green colour blindness. NDVI is one hue, pale -> dark green (ColorBrewer YlGn),
#               read by lightness; zones are brown-orange vs teal (checked for colour-blind separation),
#               with "normal" a light neutral tint so the two ends stand out.
# The NDVI scale is absolute so different dates are comparable.
PALETTES = ("standard", "colorblind")
NDVI_STOPS = {  # (ndvi, (r, g, b))
    "standard": [
        (0.0, (165, 0, 38)), (0.2, (244, 109, 67)), (0.35, (254, 224, 139)),
        (0.5, (217, 239, 139)), (0.65, (102, 189, 99)), (0.8, (0, 104, 55)),
    ],
    "colorblind": [
        (0.0, (255, 255, 229)), (0.15, (247, 252, 185)), (0.3, (217, 240, 163)), (0.4, (173, 221, 142)),
        (0.5, (120, 198, 121)), (0.6, (65, 171, 93)), (0.7, (35, 132, 67)), (0.8, (0, 90, 50)),
    ],
}
ZONE_COLOURS = {
    "standard": {ZONE_WEAK: (215, 48, 39), ZONE_NORMAL: (254, 224, 139), ZONE_STRONG: (26, 152, 80)},
    "colorblind": {ZONE_WEAK: (179, 88, 6), ZONE_NORMAL: (247, 247, 247), ZONE_STRONG: (26, 154, 138)},
}
ZONE_ALPHA = {
    "standard": {ZONE_WEAK: 230, ZONE_NORMAL: 230, ZONE_STRONG: 230},
    "colorblind": {ZONE_WEAK: 230, ZONE_NORMAL: 110, ZONE_STRONG: 230},
}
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


def ndvi_rgba(ndvi: np.ndarray, palette: str = "standard") -> np.ndarray:
    stops = NDVI_STOPS[palette]
    xs = [s[0] for s in stops]
    rgba = np.zeros(ndvi.shape + (4,), dtype="uint8")
    v = np.nan_to_num(ndvi, nan=0.0)
    for ch in range(3):
        rgba[..., ch] = np.interp(v, xs, [s[1][ch] for s in stops]).astype("uint8")
    rgba[..., 3] = np.where(np.isnan(ndvi), 0, 230)
    return rgba


def render_png(ndvi: np.ndarray, src_crs: str, src_transform, mode: str = "ndvi",
               palette: str = "standard") -> tuple[bytes, tuple]:
    """PNG bytes + (west, south, east, north). mode: 'ndvi' (colour scale) or 'zones' (3 classes);
    palette: 'standard' or 'colorblind'."""
    # Zones are computed on the original pixels, then reprojected as classes
    if mode == "zones":
        zones = zone_map(ndvi).astype("float32")
        zones[zones == 0] = np.nan
        ll, bounds = to_lonlat(zones, src_crs, src_transform)
        rgba = np.zeros(ll.shape + (4,), dtype="uint8")
        for z, colour in ZONE_COLOURS[palette].items():
            rgba[ll == z, :3] = colour
            rgba[ll == z, 3] = ZONE_ALPHA[palette][z]
    else:
        ll, bounds = to_lonlat(ndvi, src_crs, src_transform)
        rgba = ndvi_rgba(ll, palette)
    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, format="PNG", optimize=True)
    return buf.getvalue(), bounds
