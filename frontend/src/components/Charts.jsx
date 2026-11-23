import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ReferenceArea, ReferenceLine, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { shortDate, t } from '../lib/i18n'

// Tooltip box that follows the light/dark theme (Recharts' default is always white)
const TIP_STYLE = { background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 10, color: 'var(--ink)', fontSize: 12 }

const C = { line: '#1f6b3a', dot: '#2e8b47', haze: '#9aa0a6', water: '#c0392b', rain: '#3b82c4', raw: '#c98a00' }

/** Crop-health (NDVI) curve: dots = each clear scene, line = smoothed, grey = haze (ignored). */
export function NdviChart({ series, lang }) {
  const data = series
    .filter((p) => p.status !== 'cloudy')
    .map((p) => ({
      label: shortDate(p.date, lang),
      clear: p.status === 'ok' ? p.ndvi : null,
      haze: p.status === 'haze' ? p.ndvi : null,
      smoothed: p.smoothed,
    }))
  if (!data.length) return null
  return (
    <section className="chart-card">
      <h3>{t('cropHealth', lang)} {lang !== 'ur' && <span className="muted small">(NDVI)</span>}</h3>
      <ResponsiveContainer width="100%" height={200}>
        <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={24} />
          <YAxis domain={[0, 1]} ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]} tick={{ fontSize: 11 }} />
          <Tooltip formatter={(v) => (v == null ? '-' : Number(v).toFixed(2))} contentStyle={TIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line name={t('chartSmoothed', lang)} dataKey="smoothed" stroke={C.line} strokeWidth={2} dot={false} connectNulls />
          <Line name={t('chartScene', lang)} dataKey="clear" stroke="none" dot={{ r: 3, fill: C.dot }} isAnimationActive={false} />
          <Line name={t('chartHaze', lang)} dataKey="haze" stroke="none" dot={{ r: 4, fill: C.haze }} isAnimationActive={false} />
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
  const fmt = (iso) => shortDate(iso, lang)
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

export function WeatherStrip({ weather, lang }) {
  const days = weather.daily.filter((d) => d.is_forecast)
  return (
    <section className="chart-card">
      <h3>{t('weather', lang)}</h3>
      <div className="weather-strip">
        {days.map((d) => (
          <div key={d.date} className="weather-day">
            <div className="small muted">{shortDate(d.date, lang)}</div>
            <div className="temp">{Math.round(d.tmax)}° <span className="muted">{Math.round(d.tmin)}°</span></div>
            <div className={d.rain >= 1 ? 'rain' : 'muted small'}>{d.rain >= 1 ? `🌧 ${d.rain}` : '☀'}</div>
          </div>
        ))}
      </div>
    </section>
  )
}
