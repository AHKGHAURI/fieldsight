import { useId, useRef, useState } from 'react'
import { AuthError, continueAsGuest, logIn, resetPassword, signUp, startSession } from '../lib/auth'
import { LANGS, t } from '../lib/i18n'
import AuthArt from './AuthArt'
import Icon from './Icon'
import Logo from './Logo'

const ERR = {
  name: 'errName', identifier: 'errIdentifier', password: 'errPassword',
  exists: 'errExists', credentials: 'errCredentials', recovery: 'errRecovery',
}

/** One labelled input with a small icon on the left. */
function Field({ id, label, icon, right, ...input }) {
  return (
    <div className="f">
      <label htmlFor={id}>{label}</label>
      <div className="f-box">
        <Icon name={icon} size={18} />
        <input id={id} {...input} />
        {right}
      </div>
    </div>
  )
}

export default function AuthPage({ lang, setLang, onAuth }) {
  const [screen, setScreen] = useState('form') // form | forgot | code
  const [mode, setMode] = useState('login') // login | signup (only used on the form screen)
  const [name, setName] = useState('')
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [pending, setPending] = useState(null) // { session, recoveryCode } waiting for "I saved my code"
  const [copied, setCopied] = useState(false)
  const uid = useId()
  const dir = LANGS.find((l) => l.id === lang)?.dir ?? 'ltr'
  const urdu = lang === 'ur' ? 'urdu' : ''
  const isSignup = mode === 'signup'

  const finish = ({ session, recoveryCode }) => {
    if (recoveryCode) { setPending({ session, recoveryCode }); setScreen('code') } else onAuth(startSession(session))
  }

  const run = async (fn) => {
    setError('')
    setBusy(true)
    try {
      finish(await fn())
    } catch (err) {
      setError(t(err instanceof AuthError ? ERR[err.code] : 'error', lang))
    } finally {
      setBusy(false)
    }
  }

  const submitForm = (e) => {
    e.preventDefault()
    run(() => (isSignup ? signUp({ name, identifier, password }) : logIn({ identifier, password })))
  }
  const submitReset = (e) => {
    e.preventDefault()
    run(() => resetPassword({ identifier, code, password }))
  }

  const go = (nextScreen, nextMode = mode) => { setScreen(nextScreen); setMode(nextMode); setError(''); setPassword('') }

  // navigator.clipboard only exists on https or localhost (not on a phone opening http://192.168.x.x),
  // so fall back to the older copy command, and if that fails too, select the code for a manual copy.
  const codeRef = useRef(null)
  const copy = async () => {
    const text = pending.recoveryCode
    let ok = false
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); ok = true }
    } catch { /* try the fallback */ }
    if (!ok) {
      const ta = document.createElement('textarea')
      ta.value = text
      ta.setAttribute('readonly', '')
      ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;font-size:16px' // 16px: no zoom on iOS
      document.body.appendChild(ta)
      ta.select()
      ta.setSelectionRange(0, text.length)
      try { ok = document.execCommand('copy') } catch { ok = false }
      ta.remove()
    }
    if (!ok && codeRef.current) {
      const range = document.createRange()
      range.selectNodeContents(codeRef.current)
      const sel = window.getSelection()
      sel.removeAllRanges()
      sel.addRange(range)
    }
    setCopied(ok ? 'yes' : 'manual')
  }

  const eye = (
    <button type="button" className="eye" onClick={() => setShowPw((s) => !s)} aria-pressed={showPw}
            aria-label={showPw ? t('hidePassword', lang) : t('showPassword', lang)}>
      <Icon name={showPw ? 'eyeOff' : 'eye'} size={18} />
    </button>
  )
  const pwType = showPw ? 'text' : 'password'

  return (
    <div className="auth" dir={dir}>
      <AuthArt />

      <div className="auth-lang lang-toggle" role="group" aria-label="Language" dir="ltr">
        {LANGS.map((l) => (
          <button key={l.id} type="button" className={l.id === lang ? 'on' : ''} onClick={() => setLang(l.id)}>{l.label}</button>
        ))}
      </div>

      <main className="auth-card">
        <div className="phulkari auth-band" aria-hidden="true" />
        <div className="auth-brand">
          <Logo size={34} />
          <span className="brand-names">
            <span className="brand-ur" lang="ur" dir="rtl">فصل نگہبان</span>
            <span className="brand-en" lang="en">Fasal Nigehbaan</span>
          </span>
        </div>

        {screen === 'form' && (
          <>
            <h1 className={urdu}>{isSignup ? t('signup', lang) : t('login', lang)}</h1>
            <p className={`auth-sub ${urdu}`}>{isSignup ? t('signupSub', lang) : t('loginSub', lang)}</p>
            <form onSubmit={submitForm} noValidate>
              {isSignup && (
                <Field id={`${uid}-n`} label={t('yourName', lang)} icon="user" value={name} maxLength={40}
                       onChange={(e) => setName(e.target.value)} autoComplete="name" />
              )}
              <Field id={`${uid}-i`} label={t('phoneOrEmail', lang)} icon="phone" value={identifier} dir="ltr"
                     onChange={(e) => setIdentifier(e.target.value)} autoComplete="username" placeholder="03xx xxxxxxx" />
              <Field id={`${uid}-p`} label={t('password', lang)} icon="lock" type={pwType} value={password} dir="ltr" right={eye}
                     onChange={(e) => setPassword(e.target.value)} autoComplete={isSignup ? 'new-password' : 'current-password'} />
              {isSignup
                ? <p className="hint">{t('passwordHint', lang)}</p>
                : <button type="button" className="link forgot" onClick={() => go('forgot')}>{t('forgotPassword', lang)}</button>}
              <p className="error" role="alert">{error}</p>
              <button className="primary" type="submit" disabled={busy}>{isSignup ? t('signup', lang) : t('login', lang)}</button>
            </form>

            <div className="or"><span>{t('or', lang)}</span></div>
            <button type="button" className="dark" onClick={() => onAuth(startSession(continueAsGuest()))}>{t('guest', lang)}</button>
            <p className="note">{t('guestNote', lang)}</p>

            <p className="switch">
              {isSignup ? t('haveAccount', lang) : t('noAccount', lang)}{' '}
              <button type="button" className="link" onClick={() => go('form', isSignup ? 'login' : 'signup')}>
                {isSignup ? t('login', lang) : t('signup', lang)}
              </button>
            </p>
          </>
        )}

        {screen === 'forgot' && (
          <>
            <h1 className={urdu}>{t('resetTitle', lang)}</h1>
            <p className={`auth-sub ${urdu}`}>{t('resetSub', lang)}</p>
            <form onSubmit={submitReset} noValidate>
              <Field id={`${uid}-ri`} label={t('phoneOrEmail', lang)} icon="phone" value={identifier} dir="ltr"
                     onChange={(e) => setIdentifier(e.target.value)} autoComplete="username" placeholder="03xx xxxxxxx" />
              <Field id={`${uid}-rc`} label={t('recoveryCode', lang)} icon="key" value={code} dir="ltr" placeholder="XXXX-XXXX"
                     onChange={(e) => setCode(e.target.value)} autoComplete="off" autoCapitalize="characters" />
              <Field id={`${uid}-rp`} label={t('newPassword', lang)} icon="lock" type={pwType} value={password} dir="ltr" right={eye}
                     onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
              <p className="hint">{t('passwordHint', lang)}</p>
              <p className="error" role="alert">{error}</p>
              <button className="primary" type="submit" disabled={busy}>{t('resetButton', lang)}</button>
            </form>
            <div className="help-box">
              <strong>{t('forgotNumber', lang)}</strong>
              <span>{t('forgotNumberHelp', lang)}</span>
            </div>
            <p className="switch"><button type="button" className="link" onClick={() => go('form', 'login')}>{t('backToLogin', lang)}</button></p>
          </>
        )}

        {screen === 'code' && pending && (
          <>
            <span className="badge-ok"><Icon name="check" size={26} /></span>
            <h1 className={urdu}>{t('saveCodeTitle', lang)}</h1>
            <p className={`auth-sub ${urdu}`}>{t('saveCodeHelp', lang)}</p>
            <div className="code-box" ref={codeRef} dir="ltr" aria-label={t('recoveryCode', lang)}>{pending.recoveryCode}</div>
            <button type="button" className="ghost" onClick={copy}>
              <Icon name={copied === 'yes' ? 'check' : 'copy'} size={18} />{' '}
              {copied === 'yes' ? t('copied', lang) : copied === 'manual' ? t('copyManual', lang) : t('copyCode', lang)}
            </button>
            <button type="button" className="primary" onClick={() => onAuth(startSession(pending.session))}>{t('savedCode', lang)}</button>
          </>
        )}
      </main>
    </div>
  )
}
