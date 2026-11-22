import { useCallback, useEffect, useRef, useState } from 'react'
import About from './components/About'
import AuthPage from './components/AuthPage'
import FieldCharts from './components/Charts'
import ConnectionBar from './components/ConnectionBar'
import FieldForm from './components/FieldForm'
import FieldMap from './components/FieldMap'
import Icon from './components/Icon'
import MyFields from './components/MyFields'
import StatusCard from './components/StatusCard'
import Sidebar from './components/Sidebar'
import { analyze, getAdvice, imageUrl } from './lib/api'
import { m2ToAcres, polygonAreaM2 } from './lib/geo'
import { getSession, logOut } from './lib/auth'
import { CROP_NAMES, LANGS, t } from './lib/i18n'
import { loadFields, loadSettings, newId, removeField, saveSettings, todayIso, upsertField } from './lib/storage'

const MIN_ACRES = 2

const emptyField = () => ({ id: newId(), name: '', polygon: null, crop: '', sowingDate: '', soil: 'loam', irrigations: [] })

function Workspace({ session, settings, setSettings, onLogout }) {
  const userId = session.id
  const [fields, setFields] = useState(() => loadFields(userId))
  const [view, setView] = useState('home') // home | fields | dashboard | about
  const [menuOpen, setMenuOpen] = useState(false)
  const [field, setField] = useState(emptyField)
  const [result, setResult] = useState(null)
  const [advice, setAdvice] = useState(null)
  const [improving, setImproving] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [layer, setLayer] = useState('ndvi')
  const [note, setNote] = useState('')
  const [panelMin, setPanelMin] = useState(false) // panel shrunk to a bar so the map is free
  const [mapOpen, setMapOpen] = useState(false) // phone dashboard: map strip enlarged
  const [hoverId, setHoverId] = useState(null) // field highlighted on both the map and the list
  const locateRef = useRef(null)
  const runId = useRef(0)
  const lang = settings.lang
  const today = todayIso()

  useEffect(() => { setMapOpen(false); setHoverId(null) }, [view])

  const onDrawn = useCallback((polygon) => {
    setField((f) => ({ ...f, polygon }))
    setPanelMin(false) // next step (details) needs the panel
  }, [])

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
      setPanelMin(false)
      setFields((list) => upsertField(list, { ...f, name: f.name || `Field ${list.length + 1}`, lastStatus: res.status }, userId))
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

  const navigate = (id) => {
    setMenuOpen(false)
    setPanelMin(false)
    if (id === 'home') newField()
    else if (id === 'dashboard') { if (result) setView('dashboard') }
    else setView(id)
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
    ? { url: imageUrl(layer === 'zones' ? overlayInfo.zones_url : overlayInfo.ndvi_url, settings.colorSafe ? 'colorblind' : 'standard'),
        bounds: overlayInfo.bounds }
    : null
  const langDir = LANGS.find((l) => l.id === lang)?.dir ?? 'ltr'

  // The page heading names what is on screen: on the dashboard, the field itself
  const fieldName = field.name || fields.find((f) => f.id === field.id)?.name || ''
  const viewTitle = { home: t('addField', lang), fields: t('myFields', lang), dashboard: fieldName, about: t('about', lang) }[view]
  const fieldMeta = view === 'dashboard' && result
    ? [field.crop && CROP_NAMES[field.crop]?.[lang],
       result.facts?.days_after_sowing != null && t('daysAfterSowing', lang, { n: result.facts.days_after_sowing }),
       field.polygon && `${acres.toFixed(1)} ${t('acres', lang)}`].filter(Boolean).join(' · ')
    : ''
  // What the minimized bar says, so the farmer still knows where they are
  const status = view === 'dashboard' ? result?.facts?.status : null
  const miniText = {
    home: field.polygon ? `${acres.toFixed(1)} ${t('acres', lang)}` : t('stepDraw', lang),
    fields: `${t('myFields', lang)} (${fields.length})`,
    dashboard: advice?.[lang]?.headline ?? field.name,
    about: t('about', lang),
  }[view]
  const miniIcon = { home: 'pencil', fields: 'list', about: 'info' }[view]

  return (
    <div className="app" dir={langDir}>
      <Sidebar lang={lang} view={view} hasResult={!!result} session={session} settings={settings} setSettings={setSettings}
               onNav={navigate} onLogout={onLogout} open={menuOpen} onClose={() => setMenuOpen(false)} />

      <div className="content">
        <header className="content-head">
          <button className="icon-btn burger" onClick={() => setMenuOpen(true)} aria-label={t('menu', lang)}><Icon name="menu" /></button>
          <div className="head-text">
            <h1 className={/[؀-ۿ]/.test(viewTitle) ? 'urdu' : ''}>{viewTitle}</h1>
            {fieldMeta && <p className="muted">{fieldMeta}</p>}
          </div>
        </header>
        <ConnectionBar lang={lang} />

        <main className={`stage view-${view} ${panelMin ? 'panel-min' : ''} ${mapOpen ? 'map-open' : ''}`}>
          <div className={`map-card lang-${lang}`}>
            <FieldMap polygon={field.polygon} drawing={view === 'home' && !field.polygon}
                      fields={view === 'fields' ? fields : null} hoverId={hoverId} onHover={setHoverId} onPick={openField}
                      onDrawn={onDrawn} overlay={overlay} locateRef={locateRef} lang={lang} />
            {/* Phone dashboard only (CSS): the map starts as a strip so the advice comes first */}
            <button className="map-size-btn" dir={langDir} onClick={() => setMapOpen((o) => !o)} aria-expanded={mapOpen}>
              <Icon name={mapOpen ? 'shrink' : 'expand'} size={16} />
              <span className={lang === 'ur' ? 'urdu' : ''}>{t(mapOpen ? 'mapSmaller' : 'mapBigger', lang)}</span>
            </button>
          </div>

          <aside className={`float-panel ${panelMin ? 'min' : ''}`} dir={langDir}>
            {panelMin ? (
              <button className="mini-bar" onClick={() => setPanelMin(false)} aria-expanded="false" title={t('showPanel', lang)}>
                {status ? <span className={`dot dot-${status}`} aria-hidden="true" /> : miniIcon && <Icon name={miniIcon} size={18} />}
                <span className={`mini-text ${lang === 'ur' ? 'urdu' : ''}`}>{miniText}</span>
                <span className="mini-open"><Icon name="expand" size={18} /><span>{t('showPanel', lang)}</span></span>
              </button>
            ) : (
              <button className="icon-btn panel-min-btn" onClick={() => setPanelMin(true)} aria-expanded="true"
                      aria-label={t('showMap', lang)} title={t('showMap', lang)}>
                <Icon name="shrink" />
              </button>
            )}
            <div className="panel-body" hidden={panelMin}>
            {/* one-time tip: large text exists (shown until the farmer answers it) */}
            {!settings.textTipSeen && !settings.bigText && (
              <div className="text-tip">
                <p className={lang === 'ur' ? 'urdu' : ''}>{t('textTip', lang)}</p>
                <div className="text-tip-actions">
                  <button className="btn-primary" onClick={() => setSettings((s) => ({ ...s, bigText: true, textTipSeen: true }))}>
                    A+ {t('bigText', lang)}
                  </button>
                  <button className="link-btn" onClick={() => setSettings((s) => ({ ...s, textTipSeen: true }))}>{t('noThanks', lang)}</button>
                </div>
              </div>
            )}
            {view === 'about' && <About lang={lang} onBack={() => setView(result ? 'dashboard' : 'home')} />}

            {view === 'fields' && (
              <>
                {busy && <p className="muted small">{t('analyzing', lang)}</p>}
                {error && <p className="error">{error}</p>}
                <MyFields fields={fields} lang={lang} onOpen={openField} onAdd={newField} hoverId={hoverId} onHover={setHoverId}
                          onDelete={(id) => setFields((list) => removeField(list, id, userId))} />
              </>
            )}

            {view === 'home' && (
              <>
                <ol className="steps" aria-label={t('addField', lang)}>
                  <li className={field.polygon ? 'done' : 'cur'}>{t('stepDraw', lang)}</li>
                  <li className={field.polygon ? 'cur' : ''}>{t('stepDetails', lang)}</li>
                </ol>
                {!field.polygon ? (
                  <>
                    <p className={lang === 'ur' ? 'urdu' : ''}>{t('drawHelp', lang)}</p>
                    <button className="btn" onClick={locate}><Icon name="pin" size={18} /> {t('useLocation', lang)}</button>
                  </>
                ) : (
                  <>
                    <p className="big-number">{acres.toFixed(1)} {t('acres', lang)}</p>
                    {acres < MIN_ACRES && <p className="warn">{t('smallField', lang)}</p>}
                    <FieldForm field={field} onChange={setField} onSubmit={() => run(field)} lang={lang} busy={busy} />
                    {busy && <p className="muted small">{t('firstTime', lang)}</p>}
                    <button className="link-btn" onClick={() => setField((f) => ({ ...f, polygon: null }))}>
                      <Icon name="pencil" size={16} /> {t('redraw', lang)}
                    </button>
                  </>
                )}
                {error && <p className="error">{error}</p>}
              </>
            )}

          {view === 'dashboard' && result && advice && (
            <>
              <div className="dash-head">
                <button className="link-btn back-btn" onClick={() => setView('fields')}>
                  <Icon name="arrowLeft" size={18} /> {t('myFields', lang)}
                </button>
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
                // the colour scale in words, with this field's typical greenness marked on it (scale ends at 0.8)
                <div className={`legend ${lang === 'ur' ? 'urdu' : ''} ${settings.colorSafe ? 'cb' : ''}`}>
                  <div className="ramp-wrap">
                    <span className="ramp" />
                    {result.zones?.ndvi_median != null && (
                      <span className="ramp-mark" style={{ insetInlineStart: `${Math.max(0, Math.min(100, (result.zones.ndvi_median / 0.8) * 100))}%` }}>
                        <span>{t('yourField', lang)}</span>
                      </span>
                    )}
                  </div>
                  <div className="ramp-ends"><span>{t('legendLow', lang)}</span><span>{t('legendHigh', lang)}</span></div>
                </div>
              )}
              {layer === 'zones' && overlayInfo && (
                <div className={`legend ${lang === 'ur' ? 'urdu' : ''} ${settings.colorSafe ? 'cb' : ''}`}>
                  <div className="zone-keys">
                    <span><span className="sw weak" /> {t('zoneWeak', lang)}</span>
                    <span><span className="sw normal" /> {t('zoneNormal', lang)}</span>
                    <span><span className="sw strong" /> {t('zoneStrong', lang)}</span>
                  </div>
                  <p className="small muted">{t('zoneNote', lang)}</p>
                </div>
              )}

              <FieldCharts result={result} lang={lang} today={today} />
            </>
          )}
            </div>
          </aside>
        </main>
      </div>
    </div>
  )
}

export default function App() {
  const [settings, setSettings] = useState(loadSettings)
  const [session, setSession] = useState(getSession)

  useEffect(() => saveSettings(settings), [settings])
  useEffect(() => {
    document.documentElement.classList.toggle('big-text', settings.bigText)
  }, [settings.bigText])
  // Light / Dark chosen in settings; "auto" leaves it to the phone's own setting
  useEffect(() => {
    const root = document.documentElement
    if (settings.theme === 'light' || settings.theme === 'dark') root.dataset.theme = settings.theme
    else delete root.dataset.theme
  }, [settings.theme])

  const handleLogout = () => {
    logOut()
    setSession(null)
  }

  if (!session) {
    return <AuthPage lang={settings.lang} setLang={(l) => setSettings((s) => ({ ...s, lang: l }))} onAuth={setSession} />
  }
  // key = user id: switching accounts remounts the workspace, so no data leaks between users
  return <Workspace key={session.id} session={session} settings={settings} setSettings={setSettings} onLogout={handleLogout} />
}
