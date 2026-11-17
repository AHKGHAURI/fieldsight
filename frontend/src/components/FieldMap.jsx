import { useEffect, useRef } from 'react'
import { MapContainer, TileLayer, useMap } from 'react-leaflet'
import '@geoman-io/leaflet-geoman-free'
import 'leaflet/dist/leaflet.css'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import { layerToPolygon } from '../lib/geo'

const FAISALABAD = [31.42, 73.08] // Leaflet uses [lat, lon]

/** Adds polygon drawing tools; keeps exactly one field polygon on the map. */
function DrawControl({ onChange }) {
  const map = useMap()
  const fieldLayer = useRef(null)

  useEffect(() => {
    map.pm.addControls({
      position: 'topleft',
      drawPolygon: true,
      drawMarker: false, drawCircleMarker: false, drawPolyline: false,
      drawRectangle: false, drawCircle: false, drawText: false,
      cutPolygon: false, rotateMode: false,
      editMode: true, dragMode: true, removalMode: true,
    })
    map.pm.setPathOptions({ color: '#f5c518', weight: 3, fillOpacity: 0.1 })

    const emit = () => onChange(fieldLayer.current ? layerToPolygon(fieldLayer.current) : null)

    const handleCreate = (e) => {
      if (fieldLayer.current) map.removeLayer(fieldLayer.current) // one field at a time
      fieldLayer.current = e.layer
      e.layer.on('pm:edit', emit)
      e.layer.on('pm:dragend', emit)
      emit()
    }
    const handleRemove = (e) => {
      if (e.layer === fieldLayer.current) {
        fieldLayer.current = null
        emit()
      }
    }
    map.on('pm:create', handleCreate)
    map.on('pm:remove', handleRemove)
    return () => {
      map.off('pm:create', handleCreate)
      map.off('pm:remove', handleRemove)
      map.pm.removeControls()
    }
  }, [map, onChange])

  return null
}

/** Exposes a "fly to my location" function to the parent. */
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

export default function FieldMap({ onPolygonChange, locateRef }) {
  return (
    <MapContainer center={FAISALABAD} zoom={15} className="field-map">
      <TileLayer
        url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        attribution="Imagery &copy; Esri, Maxar, Earthstar Geographics, and the GIS User Community"
        maxZoom={19}
      />
      <DrawControl onChange={onPolygonChange} />
      <LocateHandle locateRef={locateRef} />
    </MapContainer>
  )
}
