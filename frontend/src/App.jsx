import { useCallback, useEffect, useRef, useState } from 'react'
import FieldMap from './components/FieldMap'
import { getHealth } from './lib/api'
import { m2ToAcres, pixelCount, polygonAreaM2 } from './lib/geo'

const MIN_ACRES = 2 // below this, 10 m satellite pixels give too few samples

function HealthPill() {
  const [state, setState] = useState({ status: 'checking' })
  useEffect(() => {
    getHealth().then(setState).catch(() => setState({ status: 'offline' }))
  }, [])
  const label = { checking: 'Checking server…', ok: 'Server ready', degraded: 'Data source issue', offline: 'Server offline' }
  return (
    <span className={`pill pill-${state.status}`} title={JSON.stringify(state.providers ?? {}, null, 1)}>
      {label[state.status] ?? state.status}
    </span>
  )
}

export default function App() {
  const [polygon, setPolygon] = useState(null)
  const [locateMsg, setLocateMsg] = useState('')
  const locateRef = useRef(null)
  const onPolygonChange = useCallback((p) => {
    setPolygon(p)
    if (p) console.log('Field polygon (GeoJSON, [lon, lat]):', JSON.stringify(p))
  }, [])

  const areaM2 = polygon ? polygonAreaM2(polygon) : 0
  const acres = m2ToAcres(areaM2)

  const locate = async () => {
    setLocateMsg('Finding your location…')
    try {
      await locateRef.current?.()
      setLocateMsg('')
    } catch (e) {
      setLocateMsg(`Could not get location: ${e.message}`)
    }
  }

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>Fasal Nigehbaan</h1>
          <p className="tagline">Crop health &amp; irrigation advice from satellite</p>
        </div>
        <HealthPill />
      </header>

      <main className="layout">
        <FieldMap onPolygonChange={onPolygonChange} locateRef={locateRef} />

        <aside className="panel">
          <h2>Add my field</h2>
          <ol className="steps">
            <li>Zoom to your field, or <button className="link" onClick={locate}>use my location</button>.</li>
            <li>Tap the <strong>polygon tool</strong> (top-left of the map) and tap each corner of the field.</li>
            <li>Tap the first corner again to finish.</li>
          </ol>
          {locateMsg && <p className="note">{locateMsg}</p>}

          {polygon ? (
            <div className="field-info">
              <p className="big">{acres.toFixed(1)} acres</p>
              <p>≈ {pixelCount(areaM2)} satellite pixels (10 m)</p>
              {acres < MIN_ACRES && (
                <p className="warn">Field is small: satellite results will be less reliable below {MIN_ACRES} acres.</p>
              )}
              <details>
                <summary>Field boundary (GeoJSON)</summary>
                <pre>{JSON.stringify(polygon, null, 1)}</pre>
              </details>
            </div>
          ) : (
            <p className="muted">No field drawn yet.</p>
          )}
        </aside>
      </main>
    </div>
  )
}
