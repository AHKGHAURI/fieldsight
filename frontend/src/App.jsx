import { useCallback, useEffect, useRef, useState } from 'react'
import About from './components/About'
import { NdviChart, WaterChart, WeatherStrip } from './components/Charts'
import FieldForm from './components/FieldForm'
import FieldMap from './components/FieldMap'
import MyFields from './components/MyFields'
import StatusCard from './components/StatusCard'
import { analyze, getAdvice, getHealth, imageUrl } from './lib/api'
import { m2ToAcres, polygonAreaM2 } from './lib/geo'
import { LANGS, t } from './lib/i18n'
import { loadFields, loadSettings, newId, removeField, saveSettings, todayIso, upsertField } from './lib/storage'

const MIN_ACRES = 2

function HealthPill() {
  const [status, setStatus] = useState('checking')
  useEffect(() => {
    getHealth().then((h) => setStatus(h.status)).catch(() => setStatus('offline'))
  }, [])
  const label = { checking: '…', ok: '●', degraded: '● data issue', offline: '● offline' }
  return <span className={`pill pill-${status}`} title={`Server: ${status}`}>{label[status] ?? status}</span>
}

const emptyField = () => ({ id: newId(), name: '', polygon: null, crop: '', sowingDate: '', soil: 'loam', irrigations: [] })

export default function App() {
  const [settings, setSettings] = useState(loadSettings)
  const [fields, setFields] = useState(loadFields)
  const [view, setView] = useState('home') // home | dashboard | about
  const [field, setField] = useState(emptyField)
  const [result, setResult] = useState(null)
  const [advice, setAdvice] = useState(null)
  const [improving, setImproving] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [layer, setLayer] = useState('ndvi')
  const [note, setNote] = useState('')
  const locateRef = useRef(null)
  const runId = useRef(0)
  const lang = settings.lang
  const today = todayIso()

  useEffect(() => saveSettings(settings), [settings])
  useEffect(() => {
    document.documentElement.classList.toggle('big-text', settings.bigText)
  }, [settings.bigText])

  const onDrawn = useCallback((polygon) => setField((f) => ({ ...f, polygon })), [])

  const run = async (f) => {
    const id = ++runId.current
    setBusy(true)
    setError('')
    setImproving(false)
    try {
      const res = await analyze(f)
      if (id !== runId.current) return
      setResult(res)
      setAdvice(res.advice)
      setView('dashboard')
      setFields((list) => upsertField(list, { ...f, name: f.name || `Field ${list.length + 1}`, lastStatus: res.status }))
      if (res.llm_available) {
        setImproving(true)
        getAdvice(res.facts)
          .then((llm) => { if (id === runId.current) setAdvice(llm) })
          .catch(() => { /* keep template wording */ })
          .finally(() => { if (id === runId.current) setImproving(false) })
      }
    } catch (e) {
      if (id === runId.current) setError(`${t('error', lang)}: ${e.message}`)
    } finally {
      if (id === runId.current) setBusy(false)
    }
  }

  const openField = (f) => {
    setField(f)
    setResult(null)
    run(f)
  }

  const newField = () => {
    runId.current++
    setField(emptyField())
    setResult(null)
    setAdvice(null)
    setError('')
    setView('home')
  }

  const irrigatedToday = field.irrigations?.some((e) => e.date === today)
  const onIrrigated = () => {
    if (irrigatedToday) return
    const updated = { ...field, irrigations: [...(field.irrigations ?? []), { date: today, depth_mm: null }] }
    setField(updated)
    setNote(t('irrigatedSaved', lang))
    setTimeout(() => setNote(''), 4000)
    run(updated)
  }

  const locate = async () => {
    try { await locateRef.current?.() } catch (e) { setError(e.message) }
  }

  const acres = field.polygon ? m2ToAcres(polygonAreaM2(field.polygon)) : 0
  const overlayInfo = result?.zones?.overlay
  const overlay = view === 'dashboard' && overlayInfo && layer !== 'off'
    ? { url: imageUrl(layer === 'zones' ? overlayInfo.zones_url : overlayInfo.ndvi_url), bounds: overlayInfo.bounds }
    : null
  const langDir = LANGS.find((l) => l.id === lang)?.dir ?? 'ltr'

  return (
    <div className="app">
      <header className="topbar">
        <button className="brand" onClick={newField} title={t('addField', lang)}>
          <h1>Fasal Nigehbaan</h1>
          <span className="tagline">{t('cropHealth', lang)} · {t('weather', lang)} · 💧</span>
        </button>
        <div className="top-controls">
          <div className="lang-toggle" role="group" aria-label="Language">
            {LANGS.map((l) => (
              <button key={l.id} className={l.id === lang ? 'on' : ''}
                      onClick={() => setSettings((s) => ({ ...s, lang: l.id }))}>{l.label}</button>
            ))}
          </div>
          <button className={`btn-small ${settings.bigText ? 'on' : ''}`} title={t('bigText', lang)}
                  onClick={() => setSettings((s) => ({ ...s, bigText: !s.bigText }))}>A+</button>
          <button className="btn-small" onClick={() => setView('about')} title={t('about', lang)}>?</button>
          <HealthPill />
        </div>
      </header>

      <main className="layout">
        <FieldMap polygon={field.polygon} drawing={view === 'home' && !field.polygon}
                  onDrawn={onDrawn} overlay={overlay} locateRef={locateRef} />

        <aside className="panel" dir={langDir}>
          {view === 'about' && <About onBack={() => setView(result ? 'dashboard' : 'home')} />}

          {view === 'home' && (
            <>
              <h2>{t('addField', lang)}</h2>
              {!field.polygon ? (
                <>
                  <p className={lang === 'ur' ? 'urdu' : ''}>{t('drawHelp', lang)}</p>
                  <button className="btn" onClick={locate}>📍 {t('useLocation', lang)}</button>
                </>
              ) : (
                <>
                  <p className="big-number">{acres.toFixed(1)} acres</p>
                  {acres < MIN_ACRES && <p className="warn">{t('smallField', lang)}</p>}
                  <FieldForm field={field} onChange={setField} onSubmit={() => run(field)} lang={lang} busy={busy} />
                  {busy && <p className="muted small">{t('firstTime', lang)}</p>}
                  <button className="btn link-btn" onClick={() => setField((f) => ({ ...f, polygon: null }))}>
                    ✎ {t('redraw', lang)}
                  </button>
                </>
              )}
              {error && <p className="error">{error}</p>}
              <MyFields fields={fields} lang={lang} onOpen={openField}
                        onDelete={(id) => setFields((list) => removeField(list, id))} />
            </>
          )}

          {view === 'dashboard' && result && advice && (
            <>
              <div className="dash-head">
                <button className="btn" onClick={newField}>← {t('back', lang)}</button>
                <strong>{field.name}</strong>
              </div>
              <StatusCard key={`${lang}|${advice[lang].text}`}
                          result={result} advice={advice} lang={lang} improving={improving}
                          onIrrigated={onIrrigated} irrigatedToday={irrigatedToday} />
              {note && <p className="ok small">{note}</p>}
              {busy && <p className="muted small">{t('analyzing', lang)}</p>}
              {error && <p className="error">{error}</p>}

              {overlayInfo && (
                <div className="layer-toggle" role="group" aria-label={t('mapLayer', lang)}>
                  <span className="small muted">{t('mapLayer', lang)}:</span>
                  {[['ndvi', 'layerHealth'], ['zones', 'layerZones'], ['off', 'layerOff']].map(([id, key]) => (
                    <button key={id} className={layer === id ? 'on' : ''} onClick={() => setLayer(id)}>{t(key, lang)}</button>
                  ))}
                </div>
              )}
              {layer === 'ndvi' && overlayInfo && (
                <div className="legend" dir="ltr"><span>0</span><span className="ramp" /><span>0.8+</span></div>
              )}
              {layer === 'zones' && overlayInfo && (
                <div className="legend zones" dir="ltr">
                  <span className="sw weak" /> weaker <span className="sw normal" /> normal <span className="sw strong" /> stronger
                </div>
              )}

              <div dir="ltr">
                {result.ndvi && <NdviChart series={result.ndvi.series} lang={lang} />}
                {result.water_balance && <WaterChart balance={result.water_balance} lang={lang} today={today} />}
                {result.weather && <WeatherStrip weather={result.weather} lang={lang} />}
              </div>
              {result.notes?.length > 0 && (
                <ul className="notes" dir="ltr">{result.notes.map((n) => <li key={n}>{n}</li>)}</ul>
              )}
            </>
          )}
        </aside>
      </main>
    </div>
  )
}
