import { useEffect, useState } from 'react'
import { shortDate, t } from '../lib/i18n'
import { speak, stopSpeaking } from '../lib/speech'
import { todayIso } from '../lib/storage'
import Icon from './Icon'

const ICON = { green: 'check', yellow: 'alert', red: 'alert' }

/** Irrigation history unknown: ask for the last irrigation date right on the card. */
function AskLastIrrigation({ lang, sowingDate, onSave }) {
  const [day, setDay] = useState('')
  return (
    <form className="ask-irrigation" onSubmit={(e) => { e.preventDefault(); if (day) onSave(day) }}>
      <label>
        <span className="label">{t('askLastIrrigation', lang)}</span>
        <input type="date" value={day} min={sowingDate || undefined} max={todayIso()} onChange={(e) => setDay(e.target.value)} />
      </label>
      <button className="btn btn-primary" type="submit" disabled={!day}>{t('save', lang)}</button>
    </form>
  )
}

function IrrigateBy({ facts, lang }) {
  const action = facts.action
  if (!action || action === 'ask_last_irrigation') return null
  let value
  if (action === 'irrigate_now') value = t('today', lang)
  else if (action === 'no_irrigation_this_week') value = t('noWaterWeek', lang)
  else if (action === 'wait_for_rain') value = <Icon name="rain" size={28} />
  else if (facts.irrigate_by) value = shortDate(facts.irrigate_by, lang)
  else return null
  return (
    <div className="irrigate-by">
      <span className="label">{t('irrigateBy', lang)}</span>
      <span className="value">{value}</span>
    </div>
  )
}

// Sentences end with . (English / Roman Urdu), ۔ (Urdu), ! or ?
const SENTENCE = /[^.۔!?]+[.۔!?]*\s*/g
// The template intro "Gandum, buwai ko 39 din." (backend advisor.INTRO): shown under the page heading already
const INTRO = /^[^.۔!?]{1,30}[,،]\s*(بوائی کو \d+ دن|buwai ko \d+ din|\d+ days after sowing)\s*[.۔]\s*$/i
// A closing sentence about how sure we are: shown in the line under the text already
const CONFIDENCE = /یقین|اعتماد|بھروسہ|yaqeen|ya?qin|aitmad|aetmad|e'?timad|bharos|confiden|certain/i

/** What the card shows: the advice without what the card already says elsewhere (headline = card
    title, crop + days = page subtitle, confidence = line under the text). The voice still reads the
    full advice, because a listener does not see the screen. */
function displayText(a) {
  let txt = a.text.startsWith(a.headline) ? a.text.slice(a.headline.length).trim() : a.text
  const parts = txt.match(SENTENCE) ?? [txt]
  if (parts.length > 1 && INTRO.test(parts[0])) parts.shift()
  if (parts.length > 1 && CONFIDENCE.test(parts.at(-1))) parts.pop()
  // a sentence that restates the whole headline (the AI wording often does): the title says it already
  const norm = (x) => x.toLowerCase().replace(/[.۔!?،,]/g, '').replace(/\s+/g, ' ').trim()
  const head = norm(a.headline)
  const kept = head ? parts.filter((p) => !norm(p).includes(head)) : parts
  return (kept.length ? kept : parts).join('').trim()
}

export default function StatusCard({ result, advice, lang, improving, onIrrigated, irrigatedToday, sowingDate, onLastIrrigation }) {
  const [speaking, setSpeaking] = useState(false)
  const [preparing, setPreparing] = useState(false)
  const [voiceMsg, setVoiceMsg] = useState('')
  const facts = result.facts
  const a = advice[lang]
  const isUrdu = lang === 'ur'

  // Parent re-keys this card when language or text changes, so state resets; stop speech on unmount
  useEffect(() => () => stopSpeaking(), [])

  const togglePlay = async () => {
    if (speaking || preparing) {
      stopSpeaking()
      setSpeaking(false)
      setPreparing(false)
      return
    }
    // Roman Urdu is the same spoken language as Urdu: play the Urdu audio
    const voiceLang = lang === 'en' ? 'en' : 'ur'
    setVoiceMsg('')
    setPreparing(true)
    const how = await speak(advice[voiceLang].text, voiceLang, { onEnd: () => setSpeaking(false), sig: advice[voiceLang].sig })
    setPreparing(false)
    if (how) setSpeaking(true)
    else setVoiceMsg(t('noVoice', lang))
  }

  const age = facts.data_age_days
  return (
    <section className={`status-card status-${facts.status}`} aria-live="polite">
      <div className="status-top">
        <span className="status-icon" aria-hidden="true"><Icon name={ICON[facts.status]} size={24} /></span>
        <h2 className={isUrdu ? 'urdu' : ''} dir={isUrdu ? 'rtl' : 'ltr'}>{a.headline}</h2>
      </div>

      <IrrigateBy facts={facts} lang={lang} />
      {facts.action === 'ask_last_irrigation' && (
        <AskLastIrrigation lang={lang} sowingDate={sowingDate} onSave={onLastIrrigation} />
      )}

      <p className={`advice-text ${isUrdu ? 'urdu' : ''}`} dir={isUrdu ? 'rtl' : 'ltr'}>
        {displayText(a)}
      </p>
      {improving && <p className="muted small">{t('wordingImproving', lang)}</p>}

      <div className="status-meta">
        <span>{age == null ? t('noImage', lang)
          : age === 0 ? t('imageAge0', lang) : age === 1 ? t('imageAge1', lang) : t('imageAge', lang, { n: age })}</span>
        <span className={`conf conf-${facts.confidence}`}>{a.confidence}</span>
      </div>

      <div className="actions">
        <button className="btn btn-primary btn-big" onClick={togglePlay}>
          {preparing ? t('preparingVoice', lang) : speaking
            ? <><Icon name="stop" size={18} /> {t('stop', lang)}</>
            : <><Icon name="play" size={18} /> {t('play', lang)}</>}
        </button>
        {facts.action && (
          <button className="btn btn-big" onClick={onIrrigated} disabled={irrigatedToday}>
            <Icon name="drop" size={18} /> {t('irrigated', lang)}
          </button>
        )}
      </div>
      {voiceMsg && <p className="warn small">{voiceMsg}</p>}
    </section>
  )
}
