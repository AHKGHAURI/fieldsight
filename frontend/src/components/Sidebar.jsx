import { useState } from 'react'
import { LANGS, t } from '../lib/i18n'
import { askPermission, DEFAULT_REMINDER, permission } from '../lib/reminder'
import Icon from './Icon'
import Logo from './Logo'

/** Daily reminder on/off and time. Turning it on asks the browser for notification permission. */
function ReminderSetting({ lang, settings, setSettings }) {
  const reminder = settings.reminder ?? DEFAULT_REMINDER
  const [perm, setPerm] = useState(permission)
  const [tried, setTried] = useState(false) // show "blocked" only after the farmer tapped the switch
  const update = (patch) => setSettings((s) => ({ ...s, reminder: { ...(s.reminder ?? DEFAULT_REMINDER), ...patch } }))
  const toggle = async () => {
    if (reminder.on) return update({ on: false })
    const p = await askPermission()
    setPerm(p)
    setTried(true)
    if (p === 'granted') update({ on: true })
  }
  return (
    <div className="reminder-set">
      <div className="foot-row">
        <button className={`chip ${reminder.on ? 'on' : ''}`} aria-pressed={reminder.on} onClick={toggle}
                disabled={perm === 'unsupported'}>
          <Icon name="bell" size={14} /> {t('dailyReminder', lang)}
        </button>
        {reminder.on && (
          <label className="small muted reminder-time">
            {t('reminderTime', lang)}
            <input type="time" value={reminder.time} dir="ltr" onChange={(e) => e.target.value && update({ time: e.target.value })} />
          </label>
        )}
      </div>
      {perm === 'denied' && tried && <p className="small warn">{t('reminderBlocked', lang)}</p>}
      {perm === 'unsupported' && <p className="small muted">{t('reminderUnsupported', lang)}</p>}
      {reminder.on && <p className="small muted">{t('reminderOpenNote', lang)}</p>}
    </div>
  )
}

/** Left menu: navigation on top, settings and account at the bottom. On phones it slides in over the page. */
export default function Sidebar({ lang, view, hasResult, session, settings, setSettings, onNav, onLogout, open, onClose }) {
  const items = [
    { id: 'home', icon: 'plus', label: t('addField', lang) },
    { id: 'fields', icon: 'list', label: t('myFields', lang) },
    { id: 'dashboard', icon: 'grid', label: t('navDashboard', lang), disabled: !hasResult },
    { id: 'about', icon: 'info', label: t('about', lang) },
  ]
  const name = session.guest ? t('guestUser', lang) : session.name
  return (
    <>
      {open && <div className="scrim" onClick={onClose} aria-hidden="true" />}
      <nav className={`sidebar ${open ? 'open' : ''}`} aria-label={t('menu', lang)}>
        <div className="phulkari side-band" aria-hidden="true" />
        <div className="side-brand">
          <Logo size={38} />
          <div><strong>FieldSight</strong><span>{t('cropHealth', lang)}</span></div>
          <button className="icon-btn side-close" onClick={onClose} aria-label="Close"><Icon name="close" /></button>
        </div>

        <ul className="side-nav">
          {items.map((it) => (
            <li key={it.id}>
              <button className={view === it.id ? 'active' : ''} aria-current={view === it.id ? 'page' : undefined}
                      disabled={it.disabled} onClick={() => onNav(it.id)}>
                <Icon name={it.icon} /><span>{it.label}</span>
              </button>
            </li>
          ))}
        </ul>

        <div className="side-foot">
          <p className="side-title">{t('settings', lang)}</p>
          <div className="lang-toggle" role="group" aria-label="Language" dir="ltr">
            {LANGS.map((l) => (
              <button key={l.id} className={l.id === lang ? 'on' : ''}
                      onClick={() => setSettings((s) => ({ ...s, lang: l.id }))}>{l.label}</button>
            ))}
          </div>
          <div className="theme-toggle lang-toggle" role="group" aria-label={t('theme', lang)}>
            {[['light', 'themeLight'], ['dark', 'themeDark'], ['auto', 'themeAuto']].map(([id, key]) => (
              <button key={id} className={`${(settings.theme ?? 'auto') === id ? 'on' : ''} ${lang === 'ur' ? 'urdu' : ''}`} aria-pressed={(settings.theme ?? 'auto') === id}
                      onClick={() => setSettings((s) => ({ ...s, theme: id }))}>{t(key, lang)}</button>
            ))}
          </div>
          <div className="foot-row">
            <button className={`chip ${settings.bigText ? 'on' : ''}`} aria-pressed={settings.bigText}
                    onClick={() => setSettings((s) => ({ ...s, bigText: !s.bigText }))}>A+ {t('bigText', lang)}</button>
            <button className={`chip ${settings.colorSafe ? 'on' : ''}`} aria-pressed={!!settings.colorSafe}
                    onClick={() => setSettings((s) => ({ ...s, colorSafe: !s.colorSafe }))}>
              <Icon name="eye" size={14} /> {t('colorSafe', lang)}
            </button>
          </div>

          <ReminderSetting lang={lang} settings={settings} setSettings={setSettings} />

          <div className="side-user">
            <span className="avatar" aria-hidden="true">{session.guest ? '?' : (session.name || '?').trim().charAt(0).toUpperCase()}</span>
            <span className="who"><strong>{name}</strong>
              <small dir="ltr">{session.guest ? t('guestNote', lang) : session.identifier}</small></span>
            <button className="icon-btn" onClick={onLogout} title={session.guest ? t('signInToSave', lang) : t('logout', lang)}
                    aria-label={session.guest ? t('signInToSave', lang) : t('logout', lang)}><Icon name="logout" /></button>
          </div>
        </div>
      </nav>
    </>
  )
}
