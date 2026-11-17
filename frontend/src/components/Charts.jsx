import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ReferenceArea, ReferenceLine, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { shortDate, t } from '../lib/i18n'

const C = { line: '#1f6b3a', dot: '#2e8b47', haze: '#9aa0a6', water: '#c0392b', rain: '#3b82c4', raw: '#c98a00' }

/** Crop-health (NDVI) curve: dots = each clear scene, line = smoothed, grey = haze (ignored). */
export function NdviChart({ series, lang }) {
  const data = series
    .filter((p) => p.status !== 'cloudy')
    .map((p) => ({
      label: shortDate(p.date, lang === 'ur' ? 'en' : lang),
      clear: p.status === 'ok' ? p.ndvi : null,
      haze: p.status === 'haze' ? p.ndvi : null,
      smoothed: p.smoothed,
    }))
  if (!data.length) return null
  return (
    <section className="chart-card">
      <h3>{t('cropHealth', lang)} <span className="muted small">(NDVI)</span></h3>
      <ResponsiveContainer width="100%" height={200}>
        <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={24} />
          <YAxis domain={[0, 1]} ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]} tick={{ fontSize: 11 }} />
          <Tooltip formatter={(v) => (v == null ? '-' : Number(v).toFixed(2))} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line name="smoothed" dataKey="smoothed" stroke={C.line} strokeWidth={2} dot={false} connectNulls />
          <Line name="scene" dataKey="clear" stroke="none" dot={{ r: 3, fill: C.dot }} isAnimationActive={false} />
          <Line name="haze" dataKey="haze" stroke="none" dot={{ r: 4, fill: C.haze }} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </section>
  )
}

/** Water missing from the root zone (mm) with the irrigate line (RAW) and rain bars; forecast shaded. */
export function WaterChart({ balance, lang, today }) {
  const from = new Date(`${today}T00:00:00Z`) // UTC throughout: no local-timezone day shift
  from.setUTCDate(from.getUTCDate() - 14)
  const fromIso = from.toISOString().slice(0, 10)
  const rows = balance.daily.filter((r) => r.date >= fromIso)
  if (!rows.length) return null
  const fmt = (iso) => shortDate(iso, lang === 'ur' ? 'en' : lang)
  const data = rows.map((r) => ({ label: fmt(r.date), depletion: r.depletion_mm, rain: r.rain || null,
                                  forecast: r.is_forecast }))
  const firstForecast = data.find((d) => d.forecast)?.label
  const top = Math.max(balance.taw_mm, ...rows.map((r) => r.depletion_mm))
  return (
    <section className="chart-card">
      <h3>{t('waterInSoil', lang)} <span className="muted small">(mm)</span></h3>
      <ResponsiveContainer width="100%" height={200}>
        <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={24} />
          <YAxis domain={[0, Math.ceil(top / 10) * 10]} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {firstForecast && (
            <ReferenceArea x1={firstForecast} x2={data[data.length - 1].label} fill="var(--forecast)" />
          )}
          <ReferenceLine y={balance.raw_mm} stroke={C.raw} strokeDasharray="6 3"
                         label={{ value: 'irrigate', position: 'insideTopLeft', fontSize: 11, fill: C.raw }} />
          <Bar name="rain" dataKey="rain" fill={C.rain} barSize={8} />
          <Line name="water missing" dataKey="depletion" stroke={C.water} strokeWidth={2} dot={false} />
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
