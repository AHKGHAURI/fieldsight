import { useEffect, useState } from 'react'
import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { replaySeason } from '../lib/api'
import { CROP_NAMES, shortDate, t } from '../lib/i18n'
import Icon from './Icon'
import { SavedValue } from './WaterSaved'

const C = { app: '#c0392b', habit: '#8a948d', rain: '#3b82c4', raw: '#c98a00', ndvi: '#1f6b3a', warn: '#c0392b' }
const STAGE = { initial: 'stageInitial', development: 'stageDevelopment', 'mid-season': 'stageMid', 'late-season': 'stageLate' }
const fmtNum = (n) => Math.round(n).toLocaleString('en-US')

function Stat({ label, app, habit, unit, better, vs, rtl }) {
  return (
    <div className="replay-stat">
      <span className="label">{label}</span>
      {/* App number first in the reading direction (right-most in Urdu), as the legend says */}
      <span className="pair" dir={rtl ? 'rtl' : 'ltr'}>
        <b className={better === 'app' ? 'good' : ''}>{app}{unit}</b>
        <span className="muted">{vs}</span>
        <b className={better === 'habit' ? 'good' : 'muted-b'}>{habit}{unit}</b>
      </span>
    </div>
  )
}

function SoilChart({ data, lang }) {
  const small = { fontSize: 11, fill: 'var(--muted)' }
  const rows = data.daily.map((d) => ({ ...d, label: shortDate(d.date, lang), rain: d.rain >= 1 ? d.rain : null,
                                         appDot: d.app_irrigated ? 0 : null, habitDot: d.fixed_irrigated ? 0 : null }))
  const top = Math.ceil(data.taw_mm / 10) * 10
  return (
    <section className="chart-card">
      <h3>{t('waterInSoil', lang)} <span className="muted small">({t('mm', lang)})</span></h3>
      <p className={`muted small chart-help ${lang === 'ur' ? 'urdu' : ''}`} dir={lang === 'ur' ? 'rtl' : 'ltr'}>{t('replaySoilHelp', lang)}</p>
      <ResponsiveContainer width="100%" height={240}>
        <ComposedChart data={rows} margin={{ top: 10, right: 10, bottom: 0, left: -18 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
          <XAxis dataKey="label" tick={small} tickLine={false} axisLine={{ stroke: 'var(--line)' }} interval="preserveStartEnd" minTickGap={30} />
          <YAxis domain={[0, top]} tick={small} tickLine={false} axisLine={false} />
          <ReferenceLine y={data.raw_mm} stroke={C.raw} strokeDasharray="6 4" strokeWidth={1.5}
                         label={{ value: t('chartNeedsWater', lang), position: 'insideTopLeft', ...small, fill: C.raw }} />
          <Tooltip contentStyle={{ background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 10, color: 'var(--ink)', fontSize: 12 }}
                   formatter={(v, name) => (v == null ? '-' : [`${v} ${t('mm', lang)}`, name])} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar name={t('chartRain', lang)} dataKey="rain" fill={C.rain} barSize={4} />
          <Line name={t('replayHabitLine', lang, { n: data.settings.every_days })} dataKey="fixed" stroke={C.habit}
                strokeWidth={1.5} strokeDasharray="4 3" dot={false} isAnimationActive={false} />
          <Line name={t('replayAppLine', lang)} dataKey="app" stroke={C.app} strokeWidth={2.5} dot={false} isAnimationActive={false} />
          <Line name={t('replayAppWater', lang)} dataKey="appDot" stroke="none" isAnimationActive={false} legendType="circle"
                dot={{ r: 5, fill: C.rain, stroke: 'var(--soft)', strokeWidth: 2 }} activeDot={false} />
          <Line name={t('replayHabitWater', lang)} dataKey="habitDot" stroke="none" isAnimationActive={false} legendType="circle"
                dot={{ r: 3, fill: C.habit }} activeDot={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </section>
  )
}

function HealthChart({ data, lang }) {
  const small = { fontSize: 11, fill: 'var(--muted)' }
  const rows = data.ndvi.filter((p) => p.status === 'ok').map((p) => ({ label: shortDate(p.date, lang), date: p.date, ndvi: p.ndvi }))
  if (!rows.length) return null
  const warnLabels = data.weeks.filter((w) => w.vigour_falling)
    .map((w) => rows.find((r) => r.date === w.vigour_falling.to_date)?.label).filter(Boolean)
  return (
    <section className="chart-card">
      <h3>{t('cropHealth', lang)}</h3>
      <ResponsiveContainer width="100%" height={180}>
        <ComposedChart data={rows} margin={{ top: 10, right: 10, bottom: 0, left: -18 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
          <XAxis dataKey="label" tick={small} tickLine={false} interval="preserveStartEnd" minTickGap={30} />
          <YAxis domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tick={small} tickLine={false} axisLine={false} />
          {warnLabels.map((l) => <ReferenceLine key={l} x={l} stroke={C.warn} strokeDasharray="3 3" />)}
          <Tooltip contentStyle={{ background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 10, color: 'var(--ink)', fontSize: 12 }}
                   formatter={(v) => [Number(v).toFixed(2), t('diaryHealth', lang)]} />
          <Line dataKey="ndvi" stroke={C.ndvi} strokeWidth={2} dot={{ r: 2.5, fill: C.ndvi }} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
      {warnLabels.length > 0 && <p className="muted small">{t('replayWarnHelp', lang)}</p>}
    </section>
  )
}

/**
 * Season Replay: the season again, day by day with real weather. What the app would have advised vs a fixed
 * habit (irrigate every N days). field needs polygon, crop, sowingDate.
 */
export default function SeasonReplay({ field, endDate, lang, onBack, pumpCost, setPumpCost }) {
  const [every, setEvery] = useState(null) // null = crop's typical interval (server default)
  const [depth, setDepth] = useState(75)
  // Slider positions update at once; the replay is re-run only after the finger stops (no request per tick)
  const [everyDraft, setEveryDraft] = useState(null)
  const [depthDraft, setDepthDraft] = useState(75)
  useEffect(() => {
    const h = setTimeout(() => { if (everyDraft != null) setEvery(everyDraft); setDepth(depthDraft) }, 450)
    return () => clearTimeout(h)
  }, [everyDraft, depthDraft])
  const [showWeeks, setShowWeeks] = useState(false)
  const isUrdu = lang === 'ur'
  const ready = Boolean(field.polygon && field.crop && field.sowingDate)

  // One key per replay request; "busy" = the shown result is not for the current key yet
  const reqKey = JSON.stringify({ field: { polygon: field.polygon, crop: field.crop, sowingDate: field.sowingDate, soil: field.soil },
                                  endDate, everyDays: every, depthMm: depth === 75 ? undefined : depth })
  const [loaded, setLoaded] = useState({ key: null, data: null, error: null })
  useEffect(() => {
    if (!ready) return undefined
    let alive = true
    replaySeason(JSON.parse(reqKey))
      .then((r) => { if (alive) setLoaded({ key: reqKey, data: r, error: null }) })
      .catch((e) => { if (alive) setLoaded((l) => ({ key: reqKey, data: l.data, error: e.message })) })
    return () => { alive = false }
  }, [reqKey, ready])
  const data = loaded.data
  const busy = ready && loaded.key !== reqKey
  const error = loaded.error && (lang === 'en' ? `${t('error', lang)}: ${loaded.error}` : t('errorTryAgain', lang))

  const s = data?.summary
  const saved = s ? s.fixed_irrigations - s.app_irrigations : 0
  return (
    <div className="replay" dir={isUrdu ? 'rtl' : 'ltr'}>
      <div className="dash-head">
        <button className="icon-btn" onClick={onBack} aria-label={t('back', lang)}><Icon name="arrowLeft" /></button>
        <div className="dash-title">
          <strong>{t('replayTitle', lang)}</strong>
          <span className="muted small">
            {[field.name, field.crop && CROP_NAMES[field.crop]?.[lang],
              data && `${shortDate(data.sowing_date, lang)} – ${shortDate(data.end_date, lang)}`].filter(Boolean).join(' · ')}
          </span>
        </div>
      </div>

      {!ready && <p className="warn">{t('replayNeedsCrop', lang)}</p>}
      {busy && !data && <p className="muted small">{t('replayLoading', lang)}</p>}
      {error && <p className="error">{error}</p>}

      {s && (
        <>
          <section className={`replay-hero ${saved > 0 ? 'win' : ''}`}>
            <p className={`replay-headline ${isUrdu ? 'urdu' : ''}`}>
              {saved > 0
                ? t('replaySaved', lang, { app: s.app_irrigations, habit: s.fixed_irrigations, n: saved, every: data.settings.every_days })
                : t('replayNotSaved', lang, { app: s.app_irrigations, habit: s.fixed_irrigations, every: data.settings.every_days })}
            </p>
            {s.saved_mm > 0 && (
              <p className="replay-water" dir={isUrdu ? 'rtl' : 'ltr'}>
                <bdi className="nowrap"><b>{fmtNum(s.saved_m3)} {t('m3', lang)}</b></bdi>{' '}
                <bdi className="nowrap muted">({fmtNum(s.saved_mm)} {t('mm', lang)})</bdi>
              </p>
            )}
            {s.saved_mm > 0 && <p className="muted small">{t('replayWaterLabel', lang)}</p>}
            {s.saved_mm > 0 && <SavedValue summary={s} settings={data.settings} pumpCost={pumpCost} setPumpCost={setPumpCost} lang={lang} />}
          </section>

          <div className="replay-stats">
            <Stat label={t('replayStatIrrigations', lang)} app={s.app_irrigations} habit={s.fixed_irrigations} unit="" vs={t('vs', lang)} rtl={isUrdu}
                  better={s.app_irrigations < s.fixed_irrigations ? 'app' : s.app_irrigations > s.fixed_irrigations ? 'habit' : null} />
            <Stat label={t('replayStatStress', lang)} app={s.app_stress_days} habit={s.fixed_stress_days} unit="" vs={t('vs', lang)} rtl={isUrdu}
                  better={s.app_stress_days < s.fixed_stress_days ? 'app' : s.app_stress_days > s.fixed_stress_days ? 'habit' : null} />
            <Stat label={t('replayStatLost', lang)} app={fmtNum(s.app_lost_mm)} habit={fmtNum(s.fixed_lost_mm)} unit="" vs={t('vs', lang)} rtl={isUrdu}
                  better={s.app_lost_mm < s.fixed_lost_mm ? 'app' : null} />
            <p className="muted small replay-legend">{t('replayStatLegend', lang)}</p>
          </div>

          <div className="replay-controls">
            <label>
              <span>{t('replayEvery', lang, { n: everyDraft ?? data.settings.every_days })}</span>
              <input type="range" min={5} max={30} value={everyDraft ?? data.settings.every_days} dir="ltr"
                     onChange={(e) => setEveryDraft(Number(e.target.value))} />
            </label>
            <label>
              <span>{t('replayDepth', lang, { n: depthDraft })}</span>
              <input type="range" min={25} max={150} step={5} value={depthDraft} dir="ltr" onChange={(e) => setDepthDraft(Number(e.target.value))} />
            </label>
            {busy && <span className="muted small">{t('replayUpdating', lang)}</span>}
          </div>

          <div dir="ltr">
            <SoilChart data={data} lang={lang} />
            <HealthChart data={data} lang={lang} />
          </div>

          <button className="link-btn" onClick={() => setShowWeeks((v) => !v)}>
            <Icon name="list" size={16} /> {showWeeks ? t('replayHideWeeks', lang) : t('replayShowWeeks', lang, { n: data.weeks.length })}
          </button>
          {showWeeks && (
            <ul className="replay-weeks">
              {data.weeks.map((w) => (
                <li key={w.start}>
                  <span className="diary-date">
                    <strong>{shortDate(w.start, lang)}</strong>
                    <small className="muted">{t(STAGE[w.stage] ?? 'stageMid', lang)}</small>
                  </span>
                  <span className="diary-body">
                    {w.ndvi != null && <span>{t('diaryHealth', lang)} <b dir="ltr">{w.ndvi.toFixed(2)}</b></span>}
                    {w.app_irrigations.length > 0 && (
                      <span className="diary-irrigated"><Icon name="drop" size={14} /> {t('replayAppSays', lang, { date: w.app_irrigations.map((d) => shortDate(d, lang)).join('، ') })}</span>
                    )}
                    {w.fixed_irrigations.length > 0 && (
                      <span className="muted">{t('replayHabitDid', lang, { n: w.fixed_irrigations.length })}</span>
                    )}
                    {w.vigour_falling && <span className="diary-weak"><Icon name="alert" size={14} /> {t('replayWarn', lang)}</span>}
                  </span>
                </li>
              ))}
            </ul>
          )}

          <details className="replay-limits">
            <summary>{t('replayHowTitle', lang)}</summary>
            <ul>
              <li>{t('replayHow1', lang)}</li>
              <li>{t('replayHow2', lang, { every: data.settings.every_days, depth })}</li>
              <li>{t('replayHow3', lang)}</li>
              <li>{t('replayHow4', lang)}</li>
              <li>{t('replayHow5', lang, { q: data.settings.pump_m3_per_hour })}</li>
            </ul>
          </details>
        </>
      )}
    </div>
  )
}
