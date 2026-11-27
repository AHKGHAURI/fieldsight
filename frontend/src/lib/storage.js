// "My fields" and settings, saved in this browser only (localStorage). Every access is guarded:
// storage can be unavailable (private mode, blocked site data) and the app must still work.

const FIELDS_KEY = 'fn.fields.v1' // guests and pre-login data; signed-in users get their own key
const SETTINGS_KEY = 'fn.settings.v1'

function read(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key)
    return raw ? JSON.parse(raw) : fallback
  } catch {
    return fallback
  }
}

function write(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value))
  } catch {
    /* storage unavailable: keep working without saving */
  }
}

const fieldsKey = (userId) => (!userId || userId === 'guest' ? FIELDS_KEY : `${FIELDS_KEY}.${userId}`)

export const loadFields = (userId) => read(fieldsKey(userId), [])
export const saveFields = (fields, userId) => write(fieldsKey(userId), fields)

// Signed-in users' changes are also sent to the server (lib/sync.js registers this); guests stay local
let onFieldChange = null
export const setFieldChangeHandler = (fn) => { onFieldChange = fn }

/** Insert or update a field by id; returns the new list. */
export function upsertField(fields, field, userId) {
  const rest = fields.filter((f) => f.id !== field.id)
  const saved = { ...field, updatedAt: new Date().toISOString() }
  const next = [saved, ...rest]
  saveFields(next, userId)
  onFieldChange?.('save', saved, userId)
  return next
}

export function removeField(fields, id, userId) {
  const next = fields.filter((f) => f.id !== id)
  saveFields(next, userId)
  onFieldChange?.('delete', { id }, userId)
  return next
}

export const loadSettings = () => ({ lang: 'ur', bigText: false, theme: 'auto', ...read(SETTINGS_KEY, {}) })
export const saveSettings = (s) => write(SETTINGS_KEY, s)

export const newId = () =>
  (window.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`)

/** Local calendar date as YYYY-MM-DD (not UTC: avoids "yesterday" late at night in Pakistan). */
export function todayIso() {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}
