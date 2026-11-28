// Daily field-check reminder, kept on the phone (no server needed).
//
// At the time the farmer picks, if any field has not been checked today, the phone shows one
// notification ("3 fields not checked today, 1 needs urgent attention"). It fires once per day.
// Limitation: it only fires while the app is open or in the background tab. If the app was fully
// closed it fires the next time the app is opened after that time (the "today's check" banner in
// My fields shows the same list). Reminders with the app fully closed would need server Web Push.

import { t } from './i18n'

const LAST_KEY = 'fn.reminded.v1' // per user: date (YYYY-MM-DD) the reminder was last shown
const RANK = { red: 0, yellow: 1, green: 2 }

export const DEFAULT_REMINDER = { on: false, time: '07:00' }

export const notificationsSupported = () => typeof window !== 'undefined' && 'Notification' in window

export const permission = () => (notificationsSupported() ? Notification.permission : 'unsupported')

/** Ask the browser for permission to show notifications; returns 'granted' | 'denied' | 'default' | 'unsupported'. */
export async function askPermission() {
  if (!notificationsSupported()) return 'unsupported'
  if (Notification.permission !== 'default') return Notification.permission
  try { return await Notification.requestPermission() } catch { return 'denied' }
}

/** Register the small service worker that shows notifications (Android Chrome needs one) and opens the app on tap. */
export async function registerWorker() {
  if (!('serviceWorker' in navigator)) return null
  try { return await navigator.serviceWorker.register('/sw.js') } catch { return null }
}

/** Fields not checked today, most urgent first. */
export function fieldsToCheck(fields, today) {
  return fields
    .filter((f) => f.lastChecked !== today)
    .sort((a, b) => (RANK[a.lastStatus] ?? 3) - (RANK[b.lastStatus] ?? 3))
}

/** True once the local clock has reached the reminder time ("HH:MM") today. */
export function timeReached(time, now = new Date()) {
  const [h, m] = String(time || DEFAULT_REMINDER.time).split(':').map(Number)
  return now.getHours() * 60 + now.getMinutes() >= h * 60 + (m || 0)
}

function lastReminded(userId) {
  try { return window.localStorage.getItem(`${LAST_KEY}.${userId}`) } catch { return null }
}
function setLastReminded(userId, day) {
  try { window.localStorage.setItem(`${LAST_KEY}.${userId}`, day) } catch { /* storage blocked */ }
}

/** Notification wording; counts only (no field names) so Urdu text stays pure Urdu. */
export function reminderText(pending, lang) {
  const urgent = pending.filter((f) => f.lastStatus === 'red').length
  const parts = [t(pending.length === 1 ? 'remindBody1' : 'remindBody', lang, { n: pending.length })]
  if (urgent) parts.push(t('remindUrgent', lang, { n: urgent }))
  return { title: t('remindTitle', lang), body: parts.join(' ') }
}

async function show({ title, body }) {
  const options = { body, icon: '/favicon.svg', badge: '/favicon.svg', tag: 'fn-daily', data: { url: '/?view=fields' } }
  const reg = await navigator.serviceWorker?.getRegistration?.().catch(() => null)
  if (reg) return reg.showNotification(title, options)
  return new Notification(title, options) // desktop browsers without a service worker
}

/**
 * Show today's reminder if it is due: reminder on, permission granted, time reached,
 * not shown yet today and at least one field still unchecked. Returns true if shown.
 */
export async function maybeRemind({ reminder, fields, userId, today, lang, now = new Date() }) {
  if (!reminder?.on || permission() !== 'granted') return false
  if (!timeReached(reminder.time, now) || lastReminded(userId) === today) return false
  const pending = fieldsToCheck(fields, today)
  if (!pending.length) return false
  setLastReminded(userId, today) // before showing: never twice, even if two tabs check at once
  try { await show(reminderText(pending, lang)); return true } catch { return false }
}
