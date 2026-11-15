"""Field geometry helpers. Coordinates are always [longitude, latitude] (GeoJSON order)."""
import hashlib
import json

from pyproj import Geod
from shapely.geometry import Polygon, shape

_GEOD = Geod(ellps="WGS84")
SQ_M_PER_ACRE = 4046.86


class FieldGeometryError(ValueError):
    """The polygon cannot be used as a field boundary."""


def normalize_polygon(geojson: dict) -> dict:
    """Validate a GeoJSON Polygon and return it with a closed outer ring rounded to 6 decimals (~0.1 m)."""
    if geojson.get("type") != "Polygon" or not geojson.get("coordinates"):
        raise FieldGeometryError("Field must be a GeoJSON Polygon")
    ring = [[round(float(x), 6), round(float(y), 6)] for x, y, *_ in geojson["coordinates"][0]]
    if ring and ring[0] != ring[-1]:
        ring.append(list(ring[0]))
    if len(ring) < 4:
        raise FieldGeometryError("Field needs at least 3 corners")
    for lon, lat in ring:
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise FieldGeometryError(f"Invalid coordinate [{lon}, {lat}]; expected [longitude, latitude]")
    poly = Polygon(ring)
    if not poly.is_valid:
        raise FieldGeometryError("Field boundary crosses itself; redraw it")
    _check_not_swapped(poly)
    return {"type": "Polygon", "coordinates": [ring]}


# Pakistan's approximate extent: the #1 beginner bug is sending [lat, lon] instead of [lon, lat]
_PK_LON, _PK_LAT = (60.5, 77.9), (23.5, 37.2)


def _in_pakistan(lon: float, lat: float) -> bool:
    return _PK_LON[0] <= lon <= _PK_LON[1] and _PK_LAT[0] <= lat <= _PK_LAT[1]


def _check_not_swapped(poly: Polygon) -> None:
    c = poly.centroid
    if not _in_pakistan(c.x, c.y) and _in_pakistan(c.y, c.x):
        raise FieldGeometryError(
            "Coordinates look swapped: send [longitude, latitude], e.g. [73.08, 31.42] for Faisalabad")


def area_m2(polygon: dict) -> float:
    """Geodesic area on the WGS84 ellipsoid, in square metres."""
    area, _ = _GEOD.geometry_area_perimeter(shape(polygon))
    return abs(area)


def field_id(polygon: dict) -> str:
    """Stable short id for a (normalized) polygon; used as the cache key."""
    payload = json.dumps(polygon["coordinates"], separators=(",", ":"))
    return hashlib.sha1(payload.encode()).hexdigest()[:16]
