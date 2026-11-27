import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ReferenceArea, ReferenceLine, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { shortDate, t, WEEKDAYS } from '../lib/i18n'
import Icon from './Icon'

// Tooltip box that follows the light/dark theme (Recharts' default is always white)
const TIP_STYLE = { background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 10, color: 'var(--ink)', fontSize: 12 }

// Rain and water shortage are checked for colour-blind separation in light and dark (see index.css)
const C = { line: 'var(--brand)', dot: 'var(--brand)', haze: '#9aa0a6', missing: 'var(--dry)', water: 'var(--dry)', rain: 'var(--water)', raw: 'var(--dry)' }
const isUrdu = (lang) => lang === 'ur'

/* ---------------------------------------------------------------- farmer view */

/** One number against a limit: how much water is left in the root zone today, and where irrigation starts. */
function SoilWaterMeter({ balance, lang, today }) {
  const rows = balance.daily
  const now = rows.find((r) => r.date === today) ?? rows.filter((r) => !r.is_forecast).at(-1)
  const last = rows.at(-1)
  if (!now || !balance.taw_mm) return null
  const pct = (dep) => Math.max(0, Math.min(100, Math.round(100 * (1 - dep / balance.taw_mm))))
  const left = pct(now.depletion_mm)
  const mark = pct(balance.raw_mm) // below this line the crop starts to struggle
  const daysAhead = last && last.date > now.date
    ? Math.round((Date.parse(last.date) - Date.parse(now.date)) / 86400000) : 0
  const urdu = isUrdu(lang) ? 'urdu' : ''
  return (
    <section className="farm-card">
      <h3 className={urdu}>{t('soilWater', lang)}</h3>
      <p className={`meter-value ${urdu}`}>{t('waterLeft', lang, { n: left })}</p>
      <div className="meter" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={left}
           aria-label={t('soilWater', lang)}>
        <span className={`meter-fill ${left <= mark ? 'low' : ''}`} style={{ inlineSize: `${left}%` }} />
        <span className="meter-mark" style={{ insetInlineStart: `${mark}%` }} />
      </div>
      <div className="meter-scale small muted">
        <span>{t('meterEmpty', lang)}</span>
        <span className="mark-label" style={{ insetInlineStart: `${mark}%` }}>{t('irrigateMark', lang)}</span>
        <span>{t('meterFull', lang)}</span>
      </div>
      {daysAhead > 0 && (
        <p className={`small muted ${urdu}`}>{t('waterLater', lang, { d: daysAhead, n: pct(last.depletion_mm) })}</p>
      )}
    </section>
  )
}

/** Crop health as a plain sentence (better / same / weaker than ~3 weeks ago) with a small trend line. */
function HealthTrend({ series, lang }) {
  const pts = series.filter((p) => p.status === 'ok' && p.smoothed != null)
  const urdu = isUrdu(lang) ? 'urdu' : ''
  let key = 'healthFew'
  let dir = null
  let windowPts = []
  if (pts.length >= 3) {
    const latest = pts.at(-1)
    const cutoff = Date.parse(latest.date) - 21 * 86400000
    const start = pts.findLastIndex((p) => Date.parse(p.date) <= cutoff)
    windowPts = pts.slice(Math.max(0, start))
    const diff = latest.smoothed - windowPts[0].smoothed
    dir = diff > 0.05 ? 'up' : diff < -0.05 ? 'down' : 'same'
    key = { up: 'healthUp', same: 'healthSame', down: 'healthDown' }[dir]
  }
  // sparkline of the same ~3 weeks the sentence talks about, no axes: the sentence carries the meaning.
  // The vertical range is at least 0.3 so day-to-day noise does not look like a big swing.
  const w = 120, h = 36
  const vals = windowPts.map((p) => p.smoothed)
  const mid = (Math.min(...vals) + Math.max(...vals)) / 2
  const span = Math.max(0.3, Math.max(...vals) - Math.min(...vals))
  const lo = mid - span / 2
  const path = vals.map((v, i) => `${i ? 'L' : 'M'}${(i / Math.max(1, vals.length - 1)) * w},${h - 4 - ((v - lo) / span) * (h - 8)}`).join(' ')
  return (
    <section className="farm-card">
      <h3 className={urdu}>{t('cropHealth', lang)}</h3>
      <p className={`health-text ${urdu} ${dir ?? ''}`}>
        {dir && <span className="trend-icon" aria-hidden="true">{{ up: '↑', same: '→', down: '↓' }[dir]}</span>}
        <span>{t(key, lang)}</span>
      </p>
      {windowPts.length >= 2 && (
        <svg className="spark" width="100%" height={h} viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" aria-hidden="true">
          <path d={path} fill="none" stroke="var(--brand)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
        </svg>
      )}
    </section>
  )
}

/** The coming days: day name, temperatures, rain. */
export function WeatherStrip({ weather, lang, today }) {
  const days = weather.daily.filter((d) => d.is_forecast)
  const urdu = isUrdu(lang) ? 'urdu' : ''
  const dayName = (iso) => {
    const diff = Math.round((Date.parse(iso) - Date.parse(today)) / 86400000)
    if (diff === 0) return t('today', lang)
    if (diff === 1) return t('tomorrow', lang)
    return WEEKDAYS[lang][new Date(`${iso}T00:00:00Z`).getUTCDay()]
  }
  const anyRain = days.some((d) => d.rain >= 1)
  return (
    <section className="farm-card">
      <h3 className={urdu}>{t('weather', lang)}</h3>
      <div className="weather-strip">
        {days.map((d) => (
          <div key={d.date} className="weather-day">
            <div className={`small muted day-name ${urdu}`}>{dayName(d.date)}</div>
            <div className="temp">{Math.round(d.tmax)}° <span className="muted">{Math.round(d.tmin)}°</span></div>
            <div className={d.rain >= 1 ? 'rain' : 'muted'}>
              {d.rain >= 1 ? <><Icon name="rain" size={14} /> {Math.round(d.rain)}</> : <Icon name="sun" size={14} />}
            </div>
          </div>
        ))}
      </div>
      {anyRain && <p className={`small muted ${urdu}`}>{t('rainNote', lang)}</p>}
    </section>
  )
}

/* ---------------------------------------------------------------- detailed charts */

const axisDate = (iso, lang) => shortDate(iso, lang === 'roman_ur' ? 'en' : lang)

/** Crop-health (NDVI) curve: dots = each clear scene, line = smoothed, grey = haze (ignored). */
export function NdviChart({ series, lang }) {
  const data = series
    .filter((p) => p.status !== 'cloudy')
    .map((p) => ({
      label: axisDate(p.date, lang),
      clear: p.status === 'ok' ? p.ndvi : null,
      haze: p.status === 'haze' ? p.ndvi : null,
      smoothed: p.smoothed,
    }))
  if (!data.length) return null
  return (
    <section className="chart-card">
      <h3 className={isUrdu(lang) ? 'urdu' : ''}>
        {t('cropHealth', lang)} {lang === 'en' && <span className="muted small">(NDVI)</span>}
      </h3>
      <ResponsiveContainer width="100%" height={210}>
        <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
          <XAxis dataKey="label" tick={{ fontSize: 12 }} interval="preserveStartEnd" minTickGap={24} />
          <YAxis domain={[0, 1]} ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]} tick={{ fontSize: 12 }} />
          <Tooltip formatter={(v) => (v == null ? '-' : Number(v).toFixed(2))} contentStyle={TIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: 13 }} />
          <Line name={t('lgSmoothed', lang)} dataKey="smoothed" stroke={C.line} strokeWidth={2} dot={false} connectNulls />
          <Line name={t('lgClear', lang)} dataKey="clear" stroke="none" dot={{ r: 4, fill: C.dot }} isAnimationActive={false} />
          <Line name={t('lgHaze', lang)} dataKey="haze" stroke="none" dot={{ r: 4, fill: C.haze }} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </section>
  )
}

/** Small themed tooltip for the water chart: date, water missing, rain, irrigation. */
function WaterTip({ active, payload, lang }) {
  const row = active && payload?.[0]?.payload
  if (!row) return null
  const mm = t('mm', lang)
  return (
    <div className="chart-tip" dir={lang === 'ur' ? 'rtl' : 'ltr'}>
      <strong>{row.label}{row.forecast ? ` · ${t('chartForecast', lang)}` : ''}</strong>
      <span style={{ color: C.water }}>{t('chartMissing', lang)}: {row.depletion} {mm}</span>
      {row.rain ? <span style={{ color: C.rain }}>{t('chartRain', lang)}: {row.rain} {mm}</span> : null}
      {row.irrigated && <span style={{ color: C.rain }}>{t('diaryIrrigated', lang)}</span>}
      <span className={row.depletion >= row.raw ? 'tip-bad' : 'tip-ok'}>
        {row.depletion >= row.raw ? t('chartNeedsWater', lang) : t('chartEnough', lang)}
      </span>
    </div>
  )
}

/**
 * "Soil bucket": how much water (mm) the root zone is short of, last 14 days + forecast.
 * 0 = soil full after rain/irrigation; top = bucket empty (TAW). Above the dashed line (RAW)
 * the crop starts to suffer, so that is when to irrigate.
 */
export function WaterChart({ balance, lang, today }) {
  const from = new Date(`${today}T00:00:00Z`) // UTC throughout: no local-timezone day shift
  from.setUTCDate(from.getUTCDate() - 14)
  const fromIso = from.toISOString().slice(0, 10)
  const rows = balance.daily.filter((r) => r.date >= fromIso)
  if (!rows.length) return null
  const fmt = (iso) => axisDate(iso, lang)
  const raw = balance.raw_mm
  const data = rows.map((r) => ({ label: fmt(r.date), depletion: r.depletion_mm, rain: r.rain || null,
                                  forecast: r.is_forecast, irrigated: r.irrigated, raw }))
  const firstForecast = data.find((d) => d.forecast)?.label
  const last = data[data.length - 1].label
  const top = Math.ceil(Math.max(balance.taw_mm, ...rows.map((r) => r.depletion_mm)) / 10) * 10
  const todayLabel = rows.some((r) => r.date === today) ? fmt(today) : null
  const small = { fontSize: 11, fill: 'var(--muted)' }
  return (
    <section className="chart-card">
      <h3>{t('waterInSoil', lang)} <span className="muted small">({t('mm', lang)})</span></h3>
      <p className={`muted small chart-help ${lang === 'ur' ? 'urdu' : ''}`} dir={lang === 'ur' ? 'rtl' : 'ltr'}>
        {t('waterHelp', lang)}
      </p>
      <ResponsiveContainer width="100%" height={220}>
        <ComposedChart data={data} margin={{ top: 18, right: 10, bottom: 0, left: -18 }}>
          {/* Background bands: below the dashed line the crop has enough water, above it needs water */}
          <ReferenceArea y1={0} y2={raw} fill="var(--ok)" fillOpacity={0.07} stroke="none" ifOverflow="hidden" />
          <ReferenceArea y1={raw} y2={top} fill="var(--bad)" fillOpacity={0.08} stroke="none" ifOverflow="hidden"
                         label={{ value: t('chartNeedsWater', lang), position: 'insideTopLeft', ...small, fill: 'var(--bad)' }} />
          {firstForecast && (
            <ReferenceArea x1={firstForecast} x2={last} fill="var(--muted)" fillOpacity={0.1} stroke="none"
                           label={{ value: t('chartForecast', lang), position: 'insideTop', ...small }} />
          )}
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
          <XAxis dataKey="label" tick={small} tickLine={false} axisLine={{ stroke: 'var(--line)' }}
                 interval="preserveStartEnd" minTickGap={24} />
          <YAxis domain={[0, top]} tick={small} tickLine={false} axisLine={false} />
          <ReferenceLine y={raw} stroke={C.raw} strokeDasharray="6 4" strokeWidth={1.5} />
          {todayLabel && (
            <ReferenceLine x={todayLabel} stroke="var(--ink)" strokeOpacity={0.5}
                           label={{ value: t('today', lang), position: 'top', ...small, fill: 'var(--ink)' }} />
          )}
          {data.filter((d) => d.irrigated).map((d) => (
            <ReferenceLine key={d.label} x={d.label} stroke={C.rain} strokeWidth={2} strokeDasharray="2 3" />
          ))}
          <Tooltip content={<WaterTip lang={lang} />} cursor={{ stroke: 'var(--muted)', strokeOpacity: 0.4 }} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar name={t('chartRain', lang)} dataKey="rain" fill={C.rain} barSize={8} radius={[3, 3, 0, 0]} />
          <Line name={t('chartMissing', lang)} dataKey="depletion" stroke={C.water} strokeWidth={2.5} isAnimationActive={false}
                dot={(p) => (p.payload.irrigated
                  ? <circle key={p.key} cx={p.cx} cy={p.cy} r={4.5} fill={C.rain} stroke="var(--soft)" strokeWidth={2} />
                  : <g key={p.key} />)}
                activeDot={{ r: 5, fill: C.water, stroke: 'var(--soft)', strokeWidth: 2 }} />
        </ComposedChart>
      </ResponsiveContainer>
    </section>
  )
}

/** Simple view first (meter, sentence, weather); the full charts behind "show details". */
export default function FieldCharts({ result, lang, today }) {
  const notes = result.notes ?? []
  const urdu = isUrdu(lang) ? 'urdu' : ''
  const hasDetails = result.ndvi || result.water_balance || notes.length > 0
  return (
    <>
      {result.water_balance && <SoilWaterMeter balance={result.water_balance} lang={lang} today={today} />}
      {result.ndvi && <HealthTrend series={result.ndvi.series} lang={lang} />}
      {result.weather && <WeatherStrip weather={result.weather} lang={lang} today={today} />}
      {hasDetails && (
        <details className="more-charts">
          <summary className={urdu}>{t('moreCharts', lang)}</summary>
          <div dir="ltr">
            {result.ndvi && <NdviChart series={result.ndvi.series} lang={lang} />}
            {result.water_balance && <WaterChart balance={result.water_balance} lang={lang} today={today} />}
            {/* technical notes from the analysis (English only): for officers, so they live with the charts */}
            {notes.length > 0 && <ul className="notes">{notes.map((n) => <li key={n}>{n}</li>)}</ul>}
          </div>
        </details>
      )}
    </>
  )
}
