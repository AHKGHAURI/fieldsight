// "My fields" and settings, saved in this browser only (localStorage). Every access is guarded:
// storage can be unavailable (private mode, blocked site data) and the app must still work.

const FIELDS_KEY = 'fn.fields.v1'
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

export const loadFields = () => read(FIELDS_KEY, [])
export const saveFields = (fields) => write(FIELDS_KEY, fields)

/** Insert or update a field by id; returns the new list. */
export function upsertField(fields, field) {
  const rest = fields.filter((f) => f.id !== field.id)
  const next = [{ ...field, updatedAt: new Date().toISOString() }, ...rest]
  saveFields(next)
  return next
}

export function removeField(fields, id) {
  const next = fields.filter((f) => f.id !== id)
  saveFields(next)
  return next
}

export const loadSettings = () => read(SETTINGS_KEY, { lang: 'ur', bigText: false })
export const saveSettings = (s) => write(SETTINGS_KEY, s)

export const newId = () =>
  (window.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`)

/** Local calendar date as YYYY-MM-DD (not UTC: avoids "yesterday" late at night in Pakistan). */
export function todayIso() {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}
