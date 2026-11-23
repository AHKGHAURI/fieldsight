"""Engine 1: Sentinel-2 L2A NDVI time series for one field (build guide sections 4.2 and 5.1).

Search Earth Search STAC -> per scene read only the field's window of red (B04), NIR (B08) and SCL
-> mask clouds/shadow/water -> NDVI. Scenes are read in parallel threads and cached per field.
"""
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import date, timedelta

# Remote Cloud-Optimized GeoTIFF tuning. Must be set before rasterio/GDAL is imported.
for _k, _v in {
    "AWS_NO_SIGN_REQUEST": "YES",
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",   # don't list S3 folders
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MULTIPLEX": "YES",
    "GDAL_HTTP_MERGE_CONSECUTIVE_RANGES": "YES",
    "GDAL_INGESTED_BYTES_AT_OPEN": "32768",         # fetch the TIFF header in one request
    "VSI_CACHE": "FALSE",                           # extra cache layer gave no speed-up in tests
    "GDAL_HTTP_TIMEOUT": "30",
    "GDAL_HTTP_MAX_RETRY": "3",
    "GDAL_HTTP_RETRY_DELAY": "1",
}.items():
    os.environ.setdefault(_k, _v)

import numpy as np  # noqa: E402
import pystac  # noqa: E402
import rasterio  # noqa: E402
from pystac_client import Client  # noqa: E402
from rasterio.enums import Resampling  # noqa: E402
from rasterio.features import geometry_mask  # noqa: E402
from rasterio.warp import transform_bounds, transform_geom  # noqa: E402
from rasterio.windows import Window, bounds as window_bounds, from_bounds  # noqa: E402
from shapely.geometry import shape  # noqa: E402

from . import config  # noqa: E402
from .cache import SceneCache, SearchCache  # noqa: E402
from .clock import today_pk  # noqa: E402
from .geo import field_id as make_field_id  # noqa: E402
from .timeseries import clean_series, summarize  # noqa: E402

log = logging.getLogger(__name__)

CLEAR_SCL = (4, 5)  # SCL classes kept: 4 = vegetation, 5 = bare soil (drops cloud, shadow, water, snow)
READ_ATTEMPTS = 3


class SatelliteError(RuntimeError):
    """The satellite catalogue could not be searched."""


@dataclass
class SceneResult:
    scene_id: str
    date: str
    cloud_cover: float | None
    n_pixels: int                 # 10 m pixels inside the field
    clear_fraction: float         # share of field pixels with clear SCL
    ndvi: float | None            # field mean NDVI over clear pixels
    crs: str
    transform: tuple              # affine of the NDVI window (6 numbers)
    bounds_lonlat: tuple          # (west, south, east, north) of the window, for map overlays


def _scale_offset(item, asset) -> tuple[float, float]:
    rb = (asset.extra_fields.get("raster:bands") or [{}])[0]
    scale, offset = rb.get("scale", 1e-4), rb.get("offset", 0.0)
    # The older 'sentinel-2-l2a' collection already removed the +1000 offset from the pixels but still
    # lists offset -0.1 in its metadata; applying it twice pushes NDVI above 1 (found in Day-1 Test B).
    if item.properties.get("earthsearch:boa_offset_applied"):
        offset = 0.0
    return scale, offset


def search_scenes(polygon: dict, start: date, end: date, max_cloud: float,
                  search_cache: SearchCache | None = None, cache_key: str | None = None) -> tuple[list, bool]:
    """Sentinel-2 items over the field, one per date (prefer a tile that fully covers the field).

    Returns (items, from_cache). The catalogue search is slow from Pakistan (5-10 s), so results are
    cached for a few hours; new scenes only arrive every few days.
    """
    if search_cache and cache_key:
        cached = search_cache.get(cache_key)
        if cached is not None:
            return [pystac.Item.from_dict(d) for d in cached], True
    try:
        client = Client.open(config.STAC_URL)
        items = list(client.search(
            collections=[config.S2_COLLECTION], intersects=polygon,
            datetime=f"{start.isoformat()}/{end.isoformat()}",
            query={"eo:cloud_cover": {"lt": max_cloud}}, max_items=500,
        ).items())
    except Exception as exc:
        raise SatelliteError(f"Satellite catalogue search failed: {exc}") from exc
    picked = pick_one_per_date(items, polygon)
    if search_cache and cache_key:
        search_cache.put(cache_key, [it.to_dict(transform_hrefs=False) for it in picked])
    return picked, False


def pick_one_per_date(items: list, polygon: dict) -> list:
    field = shape(polygon)
    best: dict = {}
    for it in items:
        d = it.datetime.date()
        covers = bool(it.geometry) and shape(it.geometry).contains(field)
        rank = (0 if covers else 1, it.properties.get("eo:cloud_cover", 100.0))
        if d not in best or rank < best[d][0]:
            best[d] = (rank, it)
    return [best[d][1] for d in sorted(best)]


def read_scene(item, polygon: dict, attempt: int = 1) -> tuple[SceneResult, np.ndarray | None]:
    """Read one scene's window over the field and compute NDVI. Returns (result, ndvi array or None).

    On a retry (attempt > 1) a query string is added to each URL: GDAL then treats it as a new file
    and does not reuse a corrupt block it may have cached in memory (S3 ignores the parameter).
    """
    red_a, nir_a, scl_a = item.assets["red"], item.assets["nir"], item.assets["scl"]
    bust = "" if attempt == 1 else f"?attempt={attempt}"
    with rasterio.open(red_a.href + bust) as red_ds:
        geom = transform_geom("EPSG:4326", red_ds.crs, polygon)
        win = from_bounds(*shape(geom).bounds, red_ds.transform).round_offsets().round_lengths()
        win = Window(win.col_off - 1, win.row_off - 1, win.width + 2, win.height + 2)  # 1-pixel margin
        transform = red_ds.window_transform(win)
        wb = window_bounds(win, red_ds.transform)
        crs = red_ds.crs
        # Boundless reads (padding outside the tile) are much slower; only needed at tile edges
        edge = (win.col_off < 0 or win.row_off < 0 or win.col_off + win.width > red_ds.width
                or win.row_off + win.height > red_ds.height)

        inside = geometry_mask([geom], out_shape=(int(win.height), int(win.width)),
                               transform=transform, invert=True)
        # SCL is 20 m: resample onto the 10 m window. Read it first so fully cloudy scenes skip red/NIR.
        with rasterio.open(scl_a.href + bust) as scl_ds:
            scl = scl_ds.read(1, window=from_bounds(*wb, scl_ds.transform), out_shape=inside.shape,
                              resampling=Resampling.nearest, boundless=edge, fill_value=0)
        clear = inside & np.isin(scl, CLEAR_SCL)
        result = SceneResult(
            scene_id=item.id, date=item.datetime.date().isoformat(),
            cloud_cover=item.properties.get("eo:cloud_cover"), n_pixels=int(inside.sum()),
            clear_fraction=0.0, ndvi=None, crs=str(crs), transform=tuple(transform)[:6],
            bounds_lonlat=tuple(round(v, 6) for v in transform_bounds(crs, "EPSG:4326", *wb)),
        )
        if not clear.any():
            return result, None
        red = red_ds.read(1, window=win, boundless=edge, fill_value=0).astype("float32")
    with rasterio.open(nir_a.href + bust) as nir_ds:
        nir = nir_ds.read(1, window=win, boundless=edge, fill_value=0).astype("float32")

    s_r, o_r = _scale_offset(item, red_a)
    s_n, o_n = _scale_offset(item, nir_a)
    red_ref, nir_ref = red * s_r + o_r, nir * s_n + o_n
    valid = clear & (red > 0) & (nir > 0) & (red_ref + nir_ref > 0)
    ndvi = np.full(red.shape, np.nan, dtype="float32")
    ndvi[valid] = (nir_ref[valid] - red_ref[valid]) / (nir_ref[valid] + red_ref[valid])

    n_in = result.n_pixels
    result.clear_fraction = round(float(valid.sum()) / n_in, 4) if n_in else 0.0
    result.ndvi = round(float(np.nanmean(ndvi)), 4) if valid.any() else None
    return result, ndvi


def _read_with_retry(item, polygon):
    for attempt in range(1, READ_ATTEMPTS + 1):
        try:
            return read_scene(item, polygon, attempt)
        except Exception as exc:  # network hiccup or corrupt block
            log.warning("scene %s attempt %d failed: %s", item.id, attempt, exc)
            if attempt == READ_ATTEMPTS:
                return None
            time.sleep(1.5 * attempt)  # back off: 1.5 s, then 3 s


def ndvi_series(polygon: dict, days_back: int, today: date | None = None,
                cache: SceneCache | None = None, search_cache: SearchCache | None = None) -> dict:
    """NDVI time series for a normalized polygon over the last `days_back` days.

    Returns a JSON-ready dict plus the latest clear scene's NDVI array and metadata under
    "_latest_array" / "_latest_meta" (not JSON; the caller removes them).
    """
    t0 = time.perf_counter()
    today = today or today_pk()
    cache = cache or SceneCache(config.CACHE_DIR)
    search_cache = search_cache or SearchCache(config.CACHE_DIR, config.S2_SEARCH_CACHE_TTL_S)
    fid = make_field_id(polygon)

    items, search_cached = search_scenes(
        polygon, today - timedelta(days=days_back), today, config.S2_MAX_CLOUD,
        search_cache=search_cache, cache_key=f"{fid}_{days_back}_{today.isoformat()}")
    t_search = time.perf_counter() - t0

    results: dict[str, tuple[dict, np.ndarray | None]] = {}
    to_read = []
    for it in items:
        hit = cache.get(fid, it.id)
        if hit:
            results[it.id] = hit
        else:
            to_read.append(it)

    failed = []
    if to_read:
        with ThreadPoolExecutor(max_workers=config.S2_READ_THREADS) as ex:
            for it, out in zip(to_read, ex.map(lambda i: _read_with_retry(i, polygon), to_read)):
                if out is None:
                    failed.append(it.id)  # not cached: retried on the next request
                    continue
                res, arr = out
                meta = asdict(res)
                cache.put(fid, it.id, meta, arr)
                results[it.id] = (meta, arr)

    metas = sorted((m for m, _ in results.values()), key=lambda m: m["date"])
    points = [{"date": m["date"], "ndvi": m["ndvi"], "clear_fraction": m["clear_fraction"],
               "cloud_cover": m["cloud_cover"], "scene_id": m["scene_id"]} for m in metas]
    series = clean_series(points, config.S2_MIN_CLEAR_FRACTION)
    summary = summarize(series, today)

    latest_meta, latest_arr = None, None
    if summary["latest"]:
        latest_id = next(p["scene_id"] for p in reversed(series) if p["status"] == "ok")
        latest_meta, latest_arr = results[latest_id]

    return {
        "field_id": fid,
        "collection": config.S2_COLLECTION,
        "period": {"start": (today - timedelta(days=days_back)).isoformat(), "end": today.isoformat()},
        "summary": summary,
        "series": series,
        "latest_scene": None if latest_meta is None else {
            "scene_id": latest_meta["scene_id"], "date": latest_meta["date"],
            "n_pixels": latest_meta["n_pixels"], "clear_fraction": latest_meta["clear_fraction"],
            "bounds_lonlat": latest_meta["bounds_lonlat"],
        },
        "timing": {"search_s": round(t_search, 2), "search_cached": search_cached, "scenes_read": len(to_read) - len(failed),
                   "scenes_from_cache": len(items) - len(to_read), "scenes_failed": failed,
                   "total_s": round(time.perf_counter() - t0, 2)},
        "_latest_array": latest_arr,
        "_latest_meta": latest_meta,
    }
