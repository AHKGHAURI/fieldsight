"""Engine 2: within-field zones from the latest clear NDVI image (build guide section 5.2).

Map zones (for colouring): below the 20th percentile = weaker, above the 80th = stronger, rest = normal.
Reported weak area: pixels more than WEAK_GAP below the field median. (A percentile split is ~20 % of
the field by definition, so it could never pass rule R3's "> 25 % of the field"; an absolute gap can.)
Edge trimming: pixels on the field's border (any of their 8 neighbours outside the field or cloud-masked) are left
out of the zones. At 10 m they mix in roads, water channels, trees and the neighbour's crop, which made the field
edge look like a "weak patch". If too few inner pixels remain (small fields, about 2 acres or less), zones are
not reported rather than guessed.
Pure numpy; the array is in the satellite's UTM grid (north is up to within ~1 degree).
"""
import numpy as np

P_LOW, P_HIGH = 20, 80
WEAK_GAP = 0.1          # "meaningful" NDVI difference from the build guide
MIN_PIXELS = 20         # below this, zones are not reliable (very small field / mostly cloud)
ZONE_WEAK, ZONE_NORMAL, ZONE_STRONG = 1, 2, 3


def interior_mask(ndvi: np.ndarray) -> np.ndarray:
    """Valid pixels whose 8 neighbours are all valid too (one 10 m ring trimmed off every edge and gap)."""
    valid = ~np.isnan(ndvi)
    padded = np.pad(valid, 1, constant_values=False)
    h, w = valid.shape
    inner = valid.copy()
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            inner &= padded[dy:dy + h, dx:dx + w]
    return inner


def zone_map(ndvi: np.ndarray) -> np.ndarray:
    """0 = no data or field edge, 1 = weaker (< p20), 2 = normal, 3 = stronger (> p80); inner pixels only."""
    out = np.zeros(ndvi.shape, dtype="uint8")
    valid = interior_mask(ndvi)
    if valid.sum() < MIN_PIXELS:
        return out
    lo, hi = np.percentile(ndvi[valid], [P_LOW, P_HIGH])
    out[valid] = ZONE_NORMAL
    out[valid & (ndvi < lo)] = ZONE_WEAK
    out[valid & (ndvi > hi)] = ZONE_STRONG
    return out


def describe_location(mask: np.ndarray, field: np.ndarray) -> str:
    """Compass description of where `mask` pixels sit inside the `field` pixels (row 0 = north)."""
    rows, cols = np.nonzero(field)
    r0, r1, c0, c1 = rows.min(), rows.max(), cols.min(), cols.max()
    half_h, half_w = max((r1 - r0) / 2, 0.5), max((c1 - c0) / 2, 0.5)
    mr, mc = np.nonzero(mask)
    dy = ((r0 + r1) / 2 - mr.mean()) / half_h   # +1 = north edge
    dx = (mc.mean() - (c0 + c1) / 2) / half_w   # +1 = east edge
    ns = "north" if dy > 0.33 else "south" if dy < -0.33 else ""
    ew = "east" if dx > 0.33 else "west" if dx < -0.33 else ""
    if ns or ew:
        return f"{ns}-{ew}" if ns and ew else ns or ew
    # Centred: compact patch in the middle, or spread over the whole field
    spread = np.hypot(np.std(mr) / half_h, np.std(mc) / half_w)
    return "scattered" if spread > 0.6 else "centre"


def analyze_zones(ndvi: np.ndarray | None) -> dict:
    """Zone statistics for the field. Returns {"available": False, "reason": ...} when not possible."""
    if ndvi is None:
        return {"available": False, "reason": "no clear satellite image"}
    field = ~np.isnan(ndvi)
    n_field = int(field.sum())
    valid = interior_mask(ndvi)
    n = int(valid.sum())
    if n < MIN_PIXELS:
        return {"available": False, "n_pixels": n_field, "n_inner_pixels": n,
                "reason": f"only {n} pixels away from the field edge ({n_field} in total); field too small for zones"}

    zones = zone_map(ndvi)
    inner = ndvi[valid]
    median = float(np.median(inner))
    p_low, p_high = (float(v) for v in np.percentile(inner, [P_LOW, P_HIGH]))
    weak = valid & (ndvi < median - WEAK_GAP)
    rest = valid & ~weak
    weak_share = float(weak.sum()) / n

    result = {
        "available": True,
        "n_pixels": n_field,          # whole field (used for confidence)
        "n_inner_pixels": n,          # away from the edge (used for zones)
        "ndvi_median": round(median, 3),
        "p20": round(p_low, 3), "p80": round(p_high, 3),
        "zone_shares_pct": {name: round(100 * float((zones == z).sum()) / n, 1)
                            for name, z in (("weaker", ZONE_WEAK), ("normal", ZONE_NORMAL),
                                            ("stronger", ZONE_STRONG))},
        "spread_p80_minus_p20": round(p_high - p_low, 3),
        "weak_zone": None,
    }
    if weak.any() and rest.any():
        gap = float(np.nanmean(ndvi[rest]) - np.nanmean(ndvi[weak]))
        result["weak_zone"] = {
            "share_pct": round(100 * weak_share, 1),
            "mean_ndvi": round(float(np.nanmean(ndvi[weak])), 3),
            "gap_vs_rest": round(gap, 3),
            "location": describe_location(weak, field),
        }
    return result
