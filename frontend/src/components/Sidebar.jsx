import { useEffect, useState } from 'react'
import { getHealth } from '../lib/api'
import { LANGS, t } from '../lib/i18n'
import Icon from './Icon'
import Logo from './Logo'

function HealthPill({ lang }) {
  const [status, setStatus] = useState('checking')
  useEffect(() => {
    getHealth().then((h) => setStatus(h.status)).catch(() => setStatus('offline'))
  }, [])
  const label = { checking: '…', ok: 'Online', degraded: 'Data issue', offline: 'Offline' }
  return (
    <span className={`pill pill-${status}`} title={`Server: ${status}`} lang={lang === 'ur' ? 'en' : undefined}>
      <i className="pill-dot" aria-hidden="true" />{label[status] ?? status}
    </span>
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
          <div>
            <strong className="brand-ur" lang="ur" dir="rtl">فصل نگہبان</strong>
            <span className="brand-en" lang="en">Fasal Nigehbaan</span>
          </div>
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
            <HealthPill lang={lang} />
          </div>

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
