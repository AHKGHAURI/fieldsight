// Geometry helpers. Coordinates are always [longitude, latitude] (GeoJSON order).

const M_PER_DEG_LAT = 111_320
const SQ_M_PER_ACRE = 4046.86

/** Convert a Leaflet polygon layer to a GeoJSON Polygon geometry ([lon, lat], closed ring). */
export function layerToPolygon(layer) {
  const ring = layer.getLatLngs()[0].map((p) => [round6(p.lng), round6(p.lat)])
  if (ring.length) ring.push([...ring[0]])
  return { type: 'Polygon', coordinates: [ring] }
}

/** Approximate area of a small polygon in square metres (local flat projection; fine for fields). */
export function polygonAreaM2(polygon) {
  const ring = polygon.coordinates[0]
  const lat0 = ring.reduce((s, p) => s + p[1], 0) / ring.length
  const mPerDegLon = M_PER_DEG_LAT * Math.cos((lat0 * Math.PI) / 180)
  let sum = 0
  for (let i = 0; i < ring.length - 1; i++) {
    const [x1, y1] = [ring[i][0] * mPerDegLon, ring[i][1] * M_PER_DEG_LAT]
    const [x2, y2] = [ring[i + 1][0] * mPerDegLon, ring[i + 1][1] * M_PER_DEG_LAT]
    sum += x1 * y2 - x2 * y1
  }
  return Math.abs(sum) / 2
}

export const m2ToAcres = (m2) => m2 / SQ_M_PER_ACRE

/** Sentinel-2 pixels are 10 m x 10 m. */
export const pixelCount = (m2) => Math.round(m2 / 100)

const round6 = (v) => Math.round(v * 1e6) / 1e6
