import { useState } from 'react'
import { seasons, statusStrip } from '../lib/diary'
import { CROP_NAMES, shortDate, t } from '../lib/i18n'
import Icon from './Icon'

const STATUS_KEY = { green: 'statusGreen', yellow: 'statusYellow', red: 'statusRed' }

function waterText(e, lang) {
  switch (e.a) {
    case 'irrigate_now': return t('diaryWaterNow', lang)
    case 'irrigate_soon': return e.by ? t('diaryWaterBy', lang, { date: shortDate(e.by, lang) }) : t('diaryWaterNow', lang)
    case 'irrigate_later': return e.by ? t('diaryWaterNext', lang, { date: shortDate(e.by, lang) }) : null
    case 'no_irrigation_this_week': return t('noWaterWeek', lang)
    case 'wait_for_rain': return t('diaryRain', lang)
    case 'ask_last_irrigation': return t('diaryAsk', lang)
    default: return null
  }
}

function Entry({ e, prev, irrigated, lang }) {
  const change = e.n != null && prev?.n != null ? Math.round((e.n - prev.n) * 100) / 100 : null
  const water = waterText(e, lang)
  return (
    <li className="diary-row">
      <span className="diary-date">
        <strong>{shortDate(e.d, lang)}</strong>
        {e.das != null && <small className="muted">{t('daysAfterSowing', lang, { n: e.das })}</small>}
      </span>
      <span className="diary-body">
        <span className={`tag tag-${e.s}`}>{t(STATUS_KEY[e.s], lang)}</span>
        {e.n != null && (
          <span className="diary-ndvi">
            {t('diaryHealth', lang)} <b dir="ltr">{e.n.toFixed(2)}</b>
            {change != null && change !== 0 && (
              <b className={change > 0 ? 'up' : 'down'} dir="ltr">{change > 0 ? '▲' : '▼'}{Math.abs(change).toFixed(2)}</b>
            )}
          </span>
        )}
        {water && <span className="diary-water"><Icon name="drop" size={14} /> {water}</span>}
        {e.wz != null && <span className="diary-weak">{t('diaryWeak', lang, { n: Math.round(e.wz) })}</span>}
        {irrigated && <span className="diary-irrigated"><Icon name="check" size={14} /> {t('diaryIrrigated', lang)}</span>}
      </span>
    </li>
  )
}

/** Day-by-day record of every check of this field: 30-day status strip + list, grouped by crop season. */
export default function FieldDiary({ field, lang, today }) {
  const [showAll, setShowAll] = useState(false)
  const groups = seasons(field.history, field)
  const irrigatedDays = new Set((field.irrigations ?? []).map((i) => i.date))
  const isUrdu = lang === 'ur'

  return (
    <section className="diary" dir={isUrdu ? 'rtl' : 'ltr'}>
      <h3 className={isUrdu ? 'urdu' : ''}><Icon name="list" size={18} /> {t('diaryTitle', lang)}</h3>
      {!groups.length && <p className="muted small">{t('diaryEmpty', lang)}</p>}
      {groups.map((g) => {
        const entries = g.current && !showAll ? g.entries.slice(0, 7) : g.entries
        const label = [g.crop && CROP_NAMES[g.crop]?.[lang], g.sow && t('diarySown', lang, { date: shortDate(g.sow, lang) })]
          .filter(Boolean).join(' · ') || t('notSure', lang)
        const body = (
          <>
            {g.current && (
              <>
                <p className="muted small">{t('diaryCount', lang, { n: g.entries.length })}</p>
                <div className="diary-strip" dir="ltr" aria-label={t('diaryLast30', lang)}>
                  {statusStrip(g.entries, today).map((c) => (
                    <i key={c.d} className={`cell cell-${c.s ?? 'none'}`}
                       title={`${shortDate(c.d, lang)}: ${c.s ? t(STATUS_KEY[c.s], lang) : '—'}`} />
                  ))}
                </div>
                <p className="muted small diary-strip-label" dir="ltr">
                  <span>{t('diary30Ago', lang)}</span><span>{t('today', lang)}</span>
                </p>
              </>
            )}
            <ul className="diary-list">
              {entries.map((e, i) => (
                <Entry key={e.d} e={e} prev={g.entries[i + 1]} irrigated={irrigatedDays.has(e.d)} lang={lang} />
              ))}
            </ul>
            {g.current && g.entries.length > 7 && (
              <button className="link-btn" onClick={() => setShowAll((v) => !v)}>
                {showAll ? t('diaryLess', lang) : t('diaryAll', lang, { n: g.entries.length })}
              </button>
            )}
          </>
        )
        return g.current ? <div key={g.key}><p className="diary-season"><strong>{label}</strong></p>{body}</div> : (
          <details key={g.key} className="diary-old">
            <summary>{t('diaryPrevSeason', lang)}: {label} ({g.entries.length})</summary>
            {body}
          </details>
        )
      })}
    </section>
  )
}
