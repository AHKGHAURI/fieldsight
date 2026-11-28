import { useCallback, useEffect, useState } from 'react'
import { getHealth } from '../lib/api'
import { t } from '../lib/i18n'
import Icon from './Icon'

/** A warning bar that appears only when something is wrong: the server can't be reached ("offline"),
    or the satellite / weather source is down ("degraded"). Nothing is shown while all is well.
    Rechecks when the phone comes back online, every minute while there is a problem, and on "try again". */
export default function ConnectionBar({ lang }) {
  const [status, setStatus] = useState('checking')
  const [busy, setBusy] = useState(false) // a check takes ~2 s (it contacts the satellite and weather services)
  const check = useCallback(() => {
    setBusy(true)
    getHealth().then((h) => setStatus(h.status === 'ok' ? 'ok' : 'degraded')).catch(() => setStatus('offline'))
      .finally(() => setBusy(false))
  }, [])

  useEffect(() => {
    check()
    const goneOffline = () => setStatus('offline')
    window.addEventListener('online', check)
    window.addEventListener('offline', goneOffline)
    return () => {
      window.removeEventListener('online', check)
      window.removeEventListener('offline', goneOffline)
    }
  }, [check])

  useEffect(() => {
    if (status !== 'offline' && status !== 'degraded') return undefined
    const id = setInterval(check, 60000)
    return () => clearInterval(id)
  }, [status, check])

  if (status !== 'offline' && status !== 'degraded') return null
  const urdu = lang === 'ur' ? 'urdu' : ''
  return (
    <div className={`conn-bar conn-${status}`} role="status">
      <Icon name="alert" size={18} />
      <span className={urdu}>{t(status === 'offline' ? 'connOffline' : 'connDegraded', lang)}</span>
      <button className={`chip ${urdu}`} onClick={check} disabled={busy} aria-busy={busy}>{busy ? '…' : t('tryAgain', lang)}</button>
    </div>
  )
}
