import { useCallback, useEffect, useRef, useState } from 'react'
import About from './components/About'
import AuthPage from './components/AuthPage'
import { NdviChart, WaterChart, WeatherStrip } from './components/Charts'
import FieldForm from './components/FieldForm'
import FieldMap from './components/FieldMap'
import Icon from './components/Icon'
import MyFields from './components/MyFields'
import StatusCard from './components/StatusCard'
import Sidebar from './components/Sidebar'
import { analyze, getAdvice, getSamples } from './lib/api'
import { useApiImage } from './lib/useApiImage'
import { m2ToAcres, polygonAreaM2 } from './lib/geo'
import { getSession, logOut } from './lib/auth'
import { CROP_NAMES, LANGS, t } from './lib/i18n'
import FieldDiary from './components/FieldDiary'
import SeasonReplay from './components/SeasonReplay'
import WaterSavedCard from './components/WaterSaved'
import { addEntry, makeEntry } from './lib/diary'
import { addIrrigation } from './lib/irrigation'
import { DEFAULT_REMINDER, fieldsToCheck, maybeRemind, registerWorker } from './lib/reminder'
import { loadFields, loadSettings, newId, removeField, saveSettings, todayIso, upsertField } from './lib/storage'
import { syncFields } from './lib/sync'

// Tapping the daily reminder opens the app at /?view=fields
function initialView() {
  try {
    const v = new URLSearchParams(window.location.search).get('view')
    if (v === 'fields') { window.history.replaceState(null, '', window.location.pathname); return 'fields' }
  } catch { /* ignore */ }
  return 'home'
}

const MIN_ACRES = 2

const emptyField = () => ({ id: newId(), name: '', polygon: null, crop: '', sowingDate: '', soil: 'loam', irrigations: [] })

function Workspace({ session, settings, setSettings, onLogout }) {
  const userId = session.id
  const [fields, setFields] = useState(() => loadFields(userId))
  // Signed in: bring in fields saved on other phones (on open, and whenever the app comes back into view)
  useEffect(() => {
    if (session.guest) return undefined
    let alive = true
    const sync = () => syncFields(session).then((list) => { if (alive && list) setFields(list) })
    const onVisible = () => { if (document.visibilityState === 'visible') sync() }
    sync()
    document.addEventListener('visibilitychange', onVisible)
    return () => { alive = false; document.removeEventListener('visibilitychange', onVisible) }
  }, [session])
  const [view, setView] = useState(initialView) // home | fields | dashboard | about | replay
  const [replayEnd, setReplayEnd] = useState(null) // past season end (replay samples); null = up to today
  const [menuOpen, setMenuOpen] = useState(false)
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

  const onDrawn = useCallback((polygon) => setField((f) => ({ ...f, polygon })), [])
  // The farmer's own cost of one tubewell hour (Rs), to turn saved water into money; kept in this phone's settings
  const setPumpCost = (v) => setSettings((st) => ({ ...st, pumpCost: v }))

  // Daily reminder: check every minute (and when the app comes back into view) whether it is due
  const reminder = settings.reminder ?? DEFAULT_REMINDER
  const remindRef = useRef(null)
  useEffect(() => {
    remindRef.current = () => maybeRemind({ reminder, fields, userId, today: todayIso(), lang })
  })
  useEffect(() => {
    if (!reminder.on) return undefined
    const check = () => remindRef.current?.()
    const onVisible = () => { if (document.visibilityState === 'visible') check() }
    check()
    const timer = setInterval(check, 60_000)
    document.addEventListener('visibilitychange', onVisible)
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', onVisible) }
  }, [reminder.on, reminder.time])
  // Tapping the notification while the app is already open: jump to My fields
  useEffect(() => {
    registerWorker()
    const sw = navigator.serviceWorker
    if (!sw) return undefined
    const onMsg = (e) => { if (e.data?.type === 'open-fields') { setMenuOpen(false); setView('fields') } }
    sw.addEventListener('message', onMsg)
    return () => sw.removeEventListener('message', onMsg)
  }, [])
  const pending = fieldsToCheck(fields, today)

  // "Try a sample field": a real field the server keeps analysed, so first-time users (and judges) see results at once
  const [samples, setSamples] = useState([])
  useEffect(() => { getSamples().then(setSamples).catch(() => setSamples([])) }, [])
  const openSample = (s) => {
    if (s.replay) { // a past season: straight into Season Replay
      runId.current++
      setField({ id: `sample-${s.id}`, name: s.name[lang] ?? s.name.en, polygon: s.polygon, crop: s.crop,
                 sowingDate: s.sowingDate, soil: s.soil, irrigations: [] })
      setResult(null)
      setReplayEnd(s.replay.endDate)
      setView('replay')
      return
    }
    const id = `sample-${s.id}`
    const saved = fields.find((f) => f.id === id)
    openField(saved ?? { id, name: s.name[lang] ?? s.name.en, polygon: s.polygon, crop: s.crop, sowingDate: s.sowingDate,
                         soil: s.soil, irrigations: s.irrigations, sample: true })
  }
  const sampleButtons = samples.length > 0 && (
    <div className="sample-try">
      <span className="muted small">{t('orTrySample', lang)}</span>
      {samples.map((s) => (
        <button key={s.id} className="btn" onClick={() => openSample(s)} disabled={busy}>
          <Icon name="satellite" size={18} /> {s.name[lang] ?? s.name.en}
        </button>
      ))}
    </div>
  )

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
      // Save today's diary entry with the field; show it on this dashboard right away
      const day = todayIso()
      const record = { lastStatus: res.status, lastChecked: day, history: addEntry(f.history, makeEntry(res.facts, f, day)) }
      setField((cur) => (cur.id === f.id ? { ...cur, ...record } : cur))
      setFields((list) => upsertField(list, { ...f, ...record, name: f.name || `Field ${list.length + 1}` }, userId))
      if (res.llm_available) {
        setImproving(true)
        getAdvice(res.facts)
          .then((llm) => { if (id === runId.current) setAdvice(llm) })
          .catch(() => { /* keep template wording */ })
          .finally(() => { if (id === runId.current) setImproving(false) })
      }
    } catch (e) {
      if (id === runId.current) setError(lang === 'en' ? `${t('error', lang)}: ${e.message}` : t('errorTryAgain', lang))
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

  // Answer to "when did you last irrigate?" on the status card: log it and refresh the advice
  const onLastIrrigation = (day) => {
    const updated = addIrrigation(field, day)
    setField(updated)
    run(updated)
  }

  const locate = async () => {
    try { await locateRef.current?.() } catch (e) { setError(e.message) }
  }

  const acres = field.polygon ? m2ToAcres(polygonAreaM2(field.polygon)) : 0
  const overlayInfo = result?.zones?.overlay
  // Loaded through apiFetch (blob: URL) so tunnels with a browser warning page still deliver the image
  const overlayPath = view === 'dashboard' && overlayInfo && layer !== 'off'
    ? (layer === 'zones' ? overlayInfo.zones_url : overlayInfo.ndvi_url)
    : null
  const overlayUrl = useApiImage(overlayPath)
  const overlay = overlayUrl ? { url: overlayUrl, bounds: overlayInfo.bounds } : null
  const langDir = LANGS.find((l) => l.id === lang)?.dir ?? 'ltr'

  // Sample fields are named in the current language (their saved name is whatever language was active then)
  const fieldName = (f) => {
    const s = f?.id?.startsWith('sample-') && samples.find((x) => `sample-${x.id}` === f.id)
    return s ? (s.name[lang] ?? s.name.en) : f?.name
  }
  const viewTitle = { home: t('addField', lang), fields: t('myFields', lang), dashboard: fieldName(field), about: t('about', lang),
                      replay: t('replayTitle', lang) }[view]
  const hello = session.guest ? t('guestUser', lang) : t('greeting', lang, { name: session.name })

  return (
    <div className="app" dir={langDir}>
      <Sidebar lang={lang} view={view} hasResult={!!result} session={session} settings={settings} setSettings={setSettings}
               onNav={navigate} onLogout={onLogout} open={menuOpen} onClose={() => setMenuOpen(false)} />

      <div className="content">
        <header className="content-head">
          <button className="icon-btn burger" onClick={() => setMenuOpen(true)} aria-label={t('menu', lang)}><Icon name="menu" /></button>
          <div>
            <h1 className={lang === 'ur' ? 'urdu' : ''}>{hello}</h1>
            <p className="muted">{viewTitle}</p>
          </div>
        </header>

        <main className="stage">
          <div className="map-card">
            <FieldMap polygon={field.polygon} drawing={view === 'home' && !field.polygon}
                      onDrawn={onDrawn} overlay={overlay} locateRef={locateRef} />
          </div>

          <aside className="float-panel" dir={langDir}>
            {view === 'replay' && (
              <SeasonReplay field={{ ...field, name: fieldName(field) }} endDate={replayEnd} lang={lang}
                            pumpCost={settings.pumpCost ?? 0} setPumpCost={setPumpCost}
                            onBack={() => (result ? setView('dashboard') : newField())} />
            )}

            {view === 'about' && <About lang={lang} onBack={() => setView(result ? 'dashboard' : 'home')} />}

            {view === 'fields' && (
              <>
                <h2>{t('myFields', lang)}</h2>
                {busy && <p className="muted small">{t('analyzing', lang)}</p>}
                {error && <p className="error">{error}</p>}
                {fields.length > 0 && (
                  <div className={`today-check ${pending.length ? '' : 'all-done'}`} role="status">
                    <Icon name={pending.length ? 'bell' : 'check'} size={20} />
                    <span className={lang === 'ur' ? 'urdu' : ''}>
                      {pending.length
                        ? t(pending.length === 1 ? 'remindBody1' : 'remindBody', lang, { n: pending.length })
                        : t('allChecked', lang)}
                    </span>
                    {pending.length > 0 && !busy && (
                      <button className="btn-primary small-btn" onClick={() => openField(pending[0])}>{t('checkNext', lang)}</button>
                    )}
                  </div>
                )}
                <MyFields fields={fields} lang={lang} today={today} nameOf={fieldName} onOpen={openField} onAdd={newField}
                          onDelete={(id) => setFields((list) => removeField(list, id, userId))} />
                {fields.length === 0 && sampleButtons}
              </>
            )}

            {view === 'home' && (
              <>
                <h2>{t('addField', lang)}</h2>
                <ol className="steps" aria-label={t('addField', lang)}>
                  <li className={field.polygon ? 'done' : 'cur'}>{t('stepDraw', lang)}</li>
                  <li className={field.polygon ? 'cur' : ''}>{t('stepDetails', lang)}</li>
                </ol>
                {!field.polygon ? (
                  <>
                    <p className={lang === 'ur' ? 'urdu' : ''}>{t('drawHelp', lang)}</p>
                    <button className="btn" onClick={locate}><Icon name="pin" size={18} /> {t('useLocation', lang)}</button>
                    {sampleButtons}
                    {busy && <p className="muted small">{t('analyzing', lang)}</p>}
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
                <button className="icon-btn" onClick={() => setView('fields')} aria-label={t('back', lang)}><Icon name="arrowLeft" /></button>
                <div className="dash-title">
                  <strong>{fieldName(field)}</strong>
                  <span className="muted small">
                    {[field.crop && CROP_NAMES[field.crop]?.[lang],
                      result.facts?.days_after_sowing != null && t('daysAfterSowing', lang, { n: result.facts.days_after_sowing })]
                      .filter(Boolean).join(' · ')}
                  </span>
                </div>
              </div>
              <StatusCard key={`${lang}|${advice[lang].text}`}
                          result={result} advice={advice} lang={lang} improving={improving}
                          onIrrigated={onIrrigated} irrigatedToday={irrigatedToday}
                          sowingDate={field.sowingDate} onLastIrrigation={onLastIrrigation} />
              {note && <p className="ok small">{note}</p>}
              <WaterSavedCard field={field} lang={lang} pumpCost={settings.pumpCost ?? 0} setPumpCost={setPumpCost}
                              onOpenReplay={() => { setReplayEnd(null); setView('replay') }} />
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
                  <span className="sw weak" /> {t('zoneWeak', lang)} <span className="sw normal" /> {t('zoneNormal', lang)} <span className="sw strong" /> {t('zoneStrong', lang)}
                </div>
              )}

              <div dir="ltr">
                {result.ndvi && <NdviChart series={result.ndvi.series} lang={lang} />}
                {result.water_balance && <WaterChart balance={result.water_balance} lang={lang} today={today} />}
                {result.weather && <WeatherStrip weather={result.weather} lang={lang} />}
              </div>
              <FieldDiary field={field} lang={lang} today={today} />
              {result.note_codes?.length > 0 && (
                <ul className="notes">{result.note_codes.map((n) => <li key={n.code}>{t(`note_${n.code}`, lang, n)}</li>)}</ul>
              )}
            </>
          )}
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
