import { Fragment, useEffect, useMemo } from 'react'
import { latLngBounds } from 'leaflet'
import { ImageOverlay, MapContainer, Polygon, TileLayer, Tooltip, useMap } from 'react-leaflet'
import '@geoman-io/leaflet-geoman-free'
import 'leaflet/dist/leaflet.css'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import { layerToPolygon } from '../lib/geo'
import { DRAW_TEXT } from '../lib/i18n'

const FAISALABAD = [31.42, 73.08] // Leaflet uses [lat, lon]
const toLatLngs = (polygon) => polygon.coordinates[0].map(([lon, lat]) => [lat, lon])

// Same meaning as the status card: green fine, yellow soon, red now; white = not checked yet
const STATUS_COLOR = { green: '#2e8b47', yellow: '#e3a920', red: '#d64532', none: '#ffffff' }

/** Polygon drawing tool. The drawn shape is handed to the parent; the parent's state is what we display. */
function DrawControl({ enabled, onDrawn, lang }) {
  const map = useMap()
  useEffect(() => {
    if (!enabled) return undefined
    // tool texts in the app's language; set before the controls are built so the toolbar uses them
    map.pm.setLang(`fn_${lang}`, DRAW_TEXT[lang] ?? DRAW_TEXT.en, 'en')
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
  }, [map, enabled, onDrawn, lang])
  return null
}

/** Zoom to the field whenever a different field is shown. */
/** fitBounds options that keep the fields clear of the panel floating over the map (desktop).
    On phones the panel sits below the map, so only a small edge padding is needed. */
function fitOptions(map, animate = true) {
  const box = map.getContainer()
  const pad = Math.min(40, box.clientHeight / 8)
  const opts = { paddingTopLeft: [pad, pad], paddingBottomRight: [pad, pad], maxZoom: 18, animate }
  const panel = box.closest('.stage')?.querySelector('.float-panel')
  if (panel && getComputedStyle(panel).position === 'absolute') {
    const p = panel.getBoundingClientRect()
    const b = box.getBoundingClientRect()
    if (p.height > b.height / 3) { // tall panel: keep fields beside it
      if (p.left + p.width / 2 > b.left + b.width / 2) opts.paddingBottomRight = [pad + (b.right - p.left), pad]
      else opts.paddingTopLeft = [pad + (p.right - b.left), pad]
    } else opts.paddingTopLeft = [pad, pad + (p.bottom - b.top)] // minimized bar: keep fields below it
  }
  return opts
}

/** Zoom to what is shown (one field, or all of them) whenever that changes. */
function FitFrame({ frame }) {
  const map = useMap()
  const key = frame ? frame.toBBoxString() : null
  useEffect(() => {
    if (!frame) return
    map.invalidateSize() // the box may have changed size in this same render (e.g. phone strip -> full map)
    map.fitBounds(frame, fitOptions(map))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, key])
  return null
}

/** Every saved field, coloured by its last status and labelled with its name. Tap to open. */
function AllFields({ fields, hoverId, onPick, onHover }) {
  return fields.filter((f) => f.polygon).map((f) => {
    const color = STATUS_COLOR[f.lastStatus] ?? STATUS_COLOR.none
    const on = f.id === hoverId
    const positions = toLatLngs(f.polygon)
    return (
      <Fragment key={f.id}>
        {/* white halo under the coloured edge: green on green crops stays visible */}
        <Polygon positions={positions} interactive={false}
                 pathOptions={{ color: '#fff', weight: on ? 8 : 6, opacity: 0.85, fill: false }} />
        <Polygon positions={positions}
                 pathOptions={{ color, weight: on ? 4 : 3, opacity: 1, fillColor: color, fillOpacity: on ? 0.6 : 0.4 }}
                 eventHandlers={{ click: () => onPick(f), mouseover: () => onHover(f.id), mouseout: () => onHover(null) }}>
          {/* keyed: Leaflet reads className only when the label is created */}
          <Tooltip key={on ? 'on' : 'off'} permanent direction="center" className={`field-label ${on ? 'on' : ''}`}>{f.name || 'Field'}</Tooltip>
        </Polygon>
      </Fragment>
    )
  })
}

/** Keep tiles correct when the map box changes size (panel minimized, phone map strip
    opened or closed), and keep the field framed in the new size. */
function ResizeWatch({ frame }) {
  const map = useMap()
  useEffect(() => {
    const ro = new ResizeObserver(() => {
      map.invalidateSize()
      if (frame) map.fitBounds(frame, fitOptions(map, false))
    })
    ro.observe(map.getContainer())
    return () => ro.disconnect()
  }, [map, frame])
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

/** `fields` set = overview of all fields; otherwise the single `polygon` being drawn or viewed. */
export default function FieldMap({ polygon, fields, hoverId, onPick, onHover, drawing, onDrawn, overlay, locateRef, lang }) {
  const overview = !!fields
  const frame = useMemo(() => {
    const pts = overview ? fields.filter((f) => f.polygon).flatMap((f) => toLatLngs(f.polygon))
      : polygon ? toLatLngs(polygon) : []
    return pts.length ? latLngBounds(pts) : null
  }, [overview, fields, polygon])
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
      {overview && <AllFields fields={fields} hoverId={hoverId} onPick={onPick} onHover={onHover} />}
      {!overview && polygon && (
        <Polygon positions={toLatLngs(polygon)}
                 pathOptions={{ color: '#f5c518', weight: 3, fill: !overlay, fillOpacity: 0.1 }} />
      )}
      <DrawControl enabled={drawing} onDrawn={onDrawn} lang={lang} />
      <FitFrame frame={frame} />
      <LocateHandle locateRef={locateRef} />
      <ResizeWatch frame={frame} />
    </MapContainer>
  )
}
