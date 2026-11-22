// Accounts for the login page.
//
// IMPORTANT: this version keeps accounts in THIS browser only (localStorage). It is fine for the
// demo, but anyone with access to the browser can read the stored data, and accounts do not follow
// the farmer to another phone. When the backend gets real users, replace the bodies of signUp()
// and logIn() with calls to the API (return the same { id, name, identifier } shape) and the rest
// of the app will not need to change.

import { newId } from './storage'

const USERS_KEY = 'fn.users.v1'
const SESSION_KEY = 'fn.session.v1'

export class AuthError extends Error {
  constructor(code) {
    super(code)
    this.code = code // name | identifier | password | exists | credentials | recovery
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

const toHex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')

/** Salted PBKDF2 where the browser allows it (https or localhost), simple fallback otherwise. */
async function hashPassword(password, salt) {
  const subtle = window.crypto?.subtle
  if (subtle) {
    const enc = new TextEncoder()
    const key = await subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveBits'])
    const bits = await subtle.deriveBits(
      { name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode(salt), iterations: 100000 }, key, 256)
    return toHex(bits)
  }
  let h = 5381
  for (const ch of `${salt}:${password}`) h = ((h << 5) + h + ch.charCodeAt(0)) >>> 0
  return `weak-${h.toString(16)}`
}

/** Accepts an email or a Pakistani/international phone number. Returns the canonical text or null. */
export function normalizeIdentifier(raw) {
  const s = (raw ?? '').trim().toLowerCase()
  if (!s) return null
  if (s.includes('@')) return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s) ? s : null
  let digits = s.replace(/[\s\-()]/g, '')
  if (!/^\+?\d{10,13}$/.test(digits)) return null
  if (digits.startsWith('+92')) digits = `0${digits.slice(3)}`
  else if (digits.startsWith('92') && digits.length === 12) digits = `0${digits.slice(2)}`
  return digits
}

const publicUser = (u) => ({ id: u.id, name: u.name, identifier: u.identifier, guest: false })

// Recovery code: shown once at sign-up. It is the only way to set a new password in this
// browser-only version (there is no server to send an SMS or email). Stored hashed, like the password.
const CODE_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789' // no 0/O, 1/I/L: easy to copy from paper
function makeRecoveryCode() {
  const bytes = new Uint8Array(8)
  if (window.crypto?.getRandomValues) window.crypto.getRandomValues(bytes)
  else bytes.forEach((_, i) => { bytes[i] = Math.floor(Math.random() * 256) })
  const chars = [...bytes].map((b) => CODE_ALPHABET[b % CODE_ALPHABET.length]).join('')
  return `${chars.slice(0, 4)}-${chars.slice(4)}`
}
const cleanCode = (c) => (c ?? '').toUpperCase().replace(/[^A-Z0-9]/g, '')

async function newRecovery() {
  const code = makeRecoveryCode()
  const salt = newId()
  return { code, recoverySalt: salt, recoveryHash: await hashPassword(cleanCode(code), salt) }
}

export const getSession = () => read(SESSION_KEY, null)

/** Saves the session so the person stays signed in until they log out. */
export function startSession(session) {
  write(SESSION_KEY, session)
  return session
}

const saveUser = (user) => write(USERS_KEY, read(USERS_KEY, []).map((u) => (u.id === user.id ? user : u)))

/** Creates the account. Returns { session, recoveryCode }; call startSession(session) once the code is shown. */
export async function signUp({ name, identifier, password }) {
  const cleanName = (name ?? '').trim().slice(0, 40)
  if (!cleanName) throw new AuthError('name')
  const id = normalizeIdentifier(identifier)
  if (!id) throw new AuthError('identifier')
  if ((password ?? '').length < 6) throw new AuthError('password')

  const users = read(USERS_KEY, [])
  if (users.some((u) => u.identifier === id)) throw new AuthError('exists')

  const salt = newId()
  const { code, recoverySalt, recoveryHash } = await newRecovery()
  const user = { id: newId(), name: cleanName, identifier: id, salt, hash: await hashPassword(password, salt), recoverySalt, recoveryHash }
  write(USERS_KEY, [...users, user])
  return { session: publicUser(user), recoveryCode: code }
}

/** Returns { session, recoveryCode }. recoveryCode is only set for accounts made before recovery codes existed. */
export async function logIn({ identifier, password }) {
  const id = normalizeIdentifier(identifier)
  const user = id && read(USERS_KEY, []).find((u) => u.identifier === id)
  // Same error for "no such user" and "wrong password" so the form does not reveal which accounts exist
  if (!user) throw new AuthError('credentials')
  if ((await hashPassword(password ?? '', user.salt)) !== user.hash) throw new AuthError('credentials')
  if (user.recoveryHash) return { session: publicUser(user), recoveryCode: null }
  const { code, recoverySalt, recoveryHash } = await newRecovery()
  saveUser({ ...user, recoverySalt, recoveryHash })
  return { session: publicUser(user), recoveryCode: code }
}

/** Forgot password: number/email + recovery code -> new password. The old code is replaced by a new one. */
export async function resetPassword({ identifier, code, password }) {
  if ((password ?? '').length < 6) throw new AuthError('password')
  const id = normalizeIdentifier(identifier)
  const user = id && read(USERS_KEY, []).find((u) => u.identifier === id)
  if (!user?.recoveryHash) throw new AuthError('recovery')
  if ((await hashPassword(cleanCode(code), user.recoverySalt)) !== user.recoveryHash) throw new AuthError('recovery')

  const salt = newId()
  const fresh = await newRecovery()
  saveUser({ ...user, salt, hash: await hashPassword(password, salt), recoverySalt: fresh.recoverySalt, recoveryHash: fresh.recoveryHash })
  return { session: publicUser(user), recoveryCode: fresh.code }
}

/** Guest keeps the data the app saved before logins existed (same storage key as before). */
export const continueAsGuest = () => ({ id: 'guest', name: '', identifier: '', guest: true })

export function logOut() {
  try {
    window.localStorage.removeItem(SESSION_KEY)
  } catch {
    /* ignore */
  }
}
