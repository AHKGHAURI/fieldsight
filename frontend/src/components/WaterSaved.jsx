import { useEffect, useState } from 'react'
import { replaySeason } from '../lib/api'
import { t } from '../lib/i18n'
import Icon from './Icon'

const fmt = (n, digits = 0) => Number(n).toLocaleString('en-US', { maximumFractionDigits: digits })

/**
 * What the saved water means for the farmer: tubewell hours (1 cusec assumption, from the server) and, if the farmer
 * entered their own cost per pumping hour, rupees. We never invent fuel or electricity prices.
 */
export function SavedValue({ summary, settings, pumpCost, setPumpCost, lang, showCostInput = true }) {
  const hours = summary.saved_pump_hours
  const rupees = pumpCost > 0 && hours > 0 ? Math.round(hours * pumpCost) : null
  return (
    <div className="saved-value">
      {hours > 0 && (
        <p className="small">
          <Icon name="drop" size={14} /> {t('savedHours', lang, { h: fmt(hours, 1), q: fmt(settings.pump_m3_per_hour) })}
          {rupees != null && <> · <b>{t('savedRupees', lang, { r: fmt(rupees) })}</b></>}
        </p>
      )}
      {showCostInput && hours > 0 && (
        <label className="pump-cost small">
          <span>{t('pumpCostLabel', lang)}</span>
          <input type="number" inputMode="numeric" min={0} step={50} dir="ltr"
                 value={pumpCost || ''} onChange={(e) => setPumpCost(Math.max(0, Number(e.target.value) || 0))} />
        </label>
      )}
    </div>
  )
}

/** Dashboard card: this season so far, following the app vs the crop's usual habit (a Season Replay up to today). */
export default function WaterSavedCard({ field, lang, pumpCost, setPumpCost, onOpenReplay }) {
  const ready = Boolean(field.polygon && field.crop && field.sowingDate)
  const key = JSON.stringify({ polygon: field.polygon, crop: field.crop, sowingDate: field.sowingDate, soil: field.soil })
  const [loaded, setLoaded] = useState({ key: null, data: null })
  useEffect(() => {
    if (!ready) return undefined
    let alive = true
    const f = JSON.parse(key)
    replaySeason({ field: f })
      .then((r) => { if (alive) setLoaded({ key, data: r }) })
      .catch(() => { if (alive) setLoaded({ key, data: null }) })
    return () => { alive = false }
  }, [key, ready])

  if (!ready) return null
  const data = loaded.key === key ? loaded.data : null
  if (!data) return <p className="muted small">{t('savedLoading', lang)}</p>
  const s = data.summary
  const every = data.settings.every_days
  let line
  if (s.saved_irrigations > 0) line = t('savedSoFar', lang, { n: s.saved_irrigations, app: s.app_irrigations, habit: s.fixed_irrigations, every })
  else if (s.fixed_stress_days > s.app_stress_days) line = t('savedStress', lang, { d: s.fixed_stress_days, every })
  else line = t('savedSame', lang, { app: s.app_irrigations, every })
  return (
    <section className={`saved-card ${s.saved_irrigations > 0 ? 'win' : ''}`}>
      <h3><Icon name="drop" size={18} /> {t('savedTitle', lang)}</h3>
      <p className={lang === 'ur' ? 'urdu' : ''}>{line}</p>
      {s.saved_m3 > 0 && (
        <p className="saved-big" dir={lang === 'ur' ? 'rtl' : 'ltr'}><bdi className="nowrap"><b>{fmt(s.saved_m3)} {t('m3', lang)}</b></bdi></p>
      )}
      {s.saved_m3 > 0 && <SavedValue summary={s} settings={data.settings} pumpCost={pumpCost} setPumpCost={setPumpCost} lang={lang} />}
      <button className="link-btn" onClick={onOpenReplay}><Icon name="chart" size={16} /> {t('replayButton', lang)}</button>
    </section>
  )
}
