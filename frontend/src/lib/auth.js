// Accounts for the login page.
//
// Accounts live on the server (backend /api/auth/*), so a farmer can log in on any phone and see the
// same fields. The session (user + token) is kept in this browser until they log out.
//
// Accounts made by the earlier browser-only version are moved to the server automatically: the first
// time such a farmer logs in (or resets with their recovery code), the password is checked against the
// copy in this browser, a server account is created, their fields are uploaded, and the new recovery
// code is shown. The local copy is then removed.

import { loadFields, saveFields } from './storage'

const BASE = import.meta.env.VITE_API_BASE ?? ''
const LEGACY_USERS_KEY = 'fn.users.v1' // accounts of the browser-only version (only read for moving)
const SESSION_KEY = 'fn.session.v1'

export class AuthError extends Error {
  constructor(code) {
    super(code)
    this.code = code // name | identifier | password | exists | credentials | recovery | network | busy
  }
}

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
    /* storage unavailable */
  }
}

/** POST to the auth API; turns failures into AuthError codes the login page can show. */
async function post(path, body, token) {
  let r
  try {
    r = await fetch(`${BASE}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: JSON.stringify(body ?? {}),
    })
  } catch {
    throw new AuthError('network')
  }
  if (r.status === 429) throw new AuthError('busy')
  if (r.status === 204) return null
  let data = null
  try { data = await r.json() } catch { /* not JSON */ }
  if (!r.ok) throw new AuthError(data?.detail?.code ?? (r.status >= 500 ? 'network' : 'credentials'))
  return data
}

/** Server reply -> the session object the app keeps (user fields + token). */
const toSession = (res) => ({ ...res.user, token: res.token })

/** The saved session. A signed-in session from the browser-only version has no server token: the farmer
    logs in once more, which moves their account and fields to the server. Guests are unaffected. */
export function getSession() {
  const session = read(SESSION_KEY, null)
  return session && !session.guest && !session.token ? null : session
}

/** Saves the session so the person stays signed in until they log out. */
export function startSession(session) {
  write(SESSION_KEY, session)
  return session
}

/** Creates the account. Returns { session, recoveryCode }; call startSession(session) once the code is shown. */
export async function signUp({ name, identifier, password }) {
  const res = await post('/api/auth/signup', { name, identifier, password })
  return { session: toSession(res), recoveryCode: res.recovery_code }
}

/** Returns { session, recoveryCode }. recoveryCode is only set when an old browser-only account was just moved. */
export async function logIn({ identifier, password }) {
  try {
    const res = await post('/api/auth/login', { identifier, password })
    return { session: toSession(res), recoveryCode: null }
  } catch (err) {
    if (err.code !== 'credentials') throw err
    const legacy = await findLegacyAccount(identifier, (u) => checkLegacy(password, u.salt, u.hash))
    if (!legacy) throw err
    return moveLegacyAccount(legacy, password, 'credentials')
  }
}

/** Forgot password: number/email + recovery code -> new password. Returns a fresh recovery code. */
export async function resetPassword({ identifier, code, password }) {
  try {
    const res = await post('/api/auth/reset', { identifier, code, password })
    return { session: toSession(res), recoveryCode: res.recovery_code }
  } catch (err) {
    if (err.code !== 'recovery') throw err
    const legacy = await findLegacyAccount(identifier,
      (u) => u.recoveryHash && checkLegacy(cleanCode(code), u.recoverySalt, u.recoveryHash))
    if (!legacy) throw err
    return moveLegacyAccount(legacy, password, 'recovery')
  }
}

/** Guest keeps everything in this browser only (same storage key as before). */
export const continueAsGuest = () => ({ id: 'guest', name: '', identifier: '', guest: true })

export function logOut() {
  const session = getSession()
  if (session?.token) post('/api/auth/logout', {}, session.token).catch(() => { /* ended on this phone anyway */ })
  try {
    window.localStorage.removeItem(SESSION_KEY)
  } catch {
    /* ignore */
  }
}

// ---- moving accounts from the browser-only version ----------------------------------------------

const cleanCode = (c) => (c ?? '').toUpperCase().replace(/[^A-Z0-9]/g, '')
const toHex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')

/** The browser-only version's password hash (PBKDF2 where available, simple fallback otherwise). */
async function legacyHash(secret, salt) {
  const subtle = window.crypto?.subtle
  if (subtle) {
    const enc = new TextEncoder()
    const key = await subtle.importKey('raw', enc.encode(secret), 'PBKDF2', false, ['deriveBits'])
    const bits = await subtle.deriveBits(
      { name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode(salt), iterations: 100000 }, key, 256)
    return toHex(bits)
  }
  let h = 5381
  for (const ch of `${salt}:${secret}`) h = ((h << 5) + h + ch.charCodeAt(0)) >>> 0
  return `weak-${h.toString(16)}`
}

async function checkLegacy(secret, salt, hash) {
  return (await legacyHash(secret ?? '', salt)) === hash
}

/** Same rules as the server, to find the old account by phone or email. */
function normalizeIdentifier(raw) {
  const s = (raw ?? '').trim().toLowerCase()
  if (!s) return null
  if (s.includes('@')) return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s) ? s : null
  let digits = s.replace(/[\s\-()]/g, '')
  if (!/^\+?\d{10,13}$/.test(digits)) return null
  if (digits.startsWith('+92')) digits = `0${digits.slice(3)}`
  else if (digits.startsWith('92') && digits.length === 12) digits = `0${digits.slice(2)}`
  return digits
}

async function findLegacyAccount(identifier, verify) {
  const id = normalizeIdentifier(identifier)
  const user = id && read(LEGACY_USERS_KEY, []).find((u) => u.identifier === id)
  return user && (await verify(user)) ? user : null
}

/** Create the server account for an old browser-only one, upload its fields, drop the local copy. */
async function moveLegacyAccount(legacy, password, failCode) {
  let res
  try {
    res = await post('/api/auth/signup', { name: legacy.name, identifier: legacy.identifier, password })
  } catch (err) {
    // The number/email is already registered on the server with another password: don't guess
    throw err.code === 'exists' ? new AuthError(failCode) : err
  }
  const session = toSession(res)
  const fields = loadFields(legacy.id)
  for (const f of fields) {
    await fetch(`${BASE}/api/fields/${encodeURIComponent(f.id)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${session.token}` },
      body: JSON.stringify(f),
    }).catch(() => { /* the next sync uploads it */ })
  }
  saveFields(fields, session.id)
  write(LEGACY_USERS_KEY, read(LEGACY_USERS_KEY, []).filter((u) => u.id !== legacy.id))
  return { session, recoveryCode: res.recovery_code }
}
