import { useEffect } from 'react'
import { ImageOverlay, MapContainer, Polygon, TileLayer, useMap } from 'react-leaflet'
import '@geoman-io/leaflet-geoman-free'
import 'leaflet/dist/leaflet.css'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import { layerToPolygon } from '../lib/geo'

const FAISALABAD = [31.42, 73.08] // Leaflet uses [lat, lon]
const toLatLngs = (polygon) => polygon.coordinates[0].map(([lon, lat]) => [lat, lon])

/** Polygon drawing tool. The drawn shape is handed to the parent; the parent's state is what we display. */
function DrawControl({ enabled, onDrawn }) {
  const map = useMap()
  useEffect(() => {
    if (!enabled) return undefined
    map.pm.addControls({
      position: 'topleft',
      drawPolygon: true,
      drawMarker: false, drawCircleMarker: false, drawPolyline: false, drawRectangle: false,
      drawCircle: false, drawText: false, cutPolygon: false, rotateMode: false,
      editMode: false, dragMode: false, removalMode: false,
    })
    map.pm.setPathOptions({ color: '#f5c518', weight: 3, fillOpacity: 0.1 })
    const handleCreate = (e) => {
      const polygon = layerToPolygon(e.layer)
      map.removeLayer(e.layer) // shown from state instead
      onDrawn(polygon)
    }
    map.on('pm:create', handleCreate)
    return () => {
      map.off('pm:create', handleCreate)
      map.pm.disableDraw()
      map.pm.removeControls()
    }
  }, [map, enabled, onDrawn])
  return null
}

/** Zoom to the field whenever a different field is shown. */
function FitField({ polygon }) {
  const map = useMap()
  const key = polygon ? JSON.stringify(polygon.coordinates[0][0]) : null
  useEffect(() => {
    if (polygon) map.fitBounds(toLatLngs(polygon), { padding: [40, 40], maxZoom: 18 })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, key])
  return null
}

/** Keep tiles correct when the map box changes size (panel minimized, phone map strip
    opened or closed), and keep the field framed in the new size. */
function ResizeWatch({ polygon }) {
  const map = useMap()
  useEffect(() => {
    const ro = new ResizeObserver(() => {
      map.invalidateSize()
      if (polygon) {
        const pad = Math.min(40, map.getContainer().clientHeight / 8)
        map.fitBounds(toLatLngs(polygon), { padding: [pad, pad], maxZoom: 18, animate: false })
      }
    })
    ro.observe(map.getContainer())
    return () => ro.disconnect()
  }, [map, polygon])
  return null
}

/** Exposes "fly to my location" to the parent. */
function LocateHandle({ locateRef }) {
  const map = useMap()
  useEffect(() => {
    locateRef.current = () =>
      new Promise((resolve, reject) => {
        if (!navigator.geolocation) return reject(new Error('Location not supported on this device'))
        navigator.geolocation.getCurrentPosition(
          (pos) => {
            map.flyTo([pos.coords.latitude, pos.coords.longitude], 17)
            resolve()
          },
          (err) => reject(new Error(err.message)),
          { enableHighAccuracy: true, timeout: 10000 },
        )
      })
  }, [map, locateRef])
  return null
}

export default function FieldMap({ polygon, drawing, onDrawn, overlay, locateRef }) {
  return (
    <MapContainer center={FAISALABAD} zoom={15} className="field-map">
      <TileLayer
        url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        attribution="Imagery &copy; Esri, Maxar, Earthstar Geographics, and the GIS User Community"
        maxZoom={19}
      />
      {overlay && (
        <ImageOverlay
          key={overlay.url}
          url={overlay.url}
          bounds={[[overlay.bounds[1], overlay.bounds[0]], [overlay.bounds[3], overlay.bounds[2]]]}
          opacity={0.8}
          className="pixelated"
        />
      )}
      {polygon && (
        <Polygon positions={toLatLngs(polygon)}
                 pathOptions={{ color: '#f5c518', weight: 3, fill: !overlay, fillOpacity: 0.1 }} />
      )}
      <DrawControl enabled={drawing} onDrawn={onDrawn} />
      <FitField polygon={polygon} />
      <LocateHandle locateRef={locateRef} />
      <ResizeWatch polygon={polygon} />
    </MapContainer>
  )
}
