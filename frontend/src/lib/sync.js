// Keeps a signed-in farmer's fields the same on every phone (server: /api/fields).
//
// The phone keeps its own copy (works offline, opens instantly); changes go to the server as they
// happen, and syncFields() merges the two when the app opens or comes back into view:
// - a field on both sides: the newer `updatedAt` wins (and is sent to the side that is behind);
// - only on the phone and never synced before: new here -> uploaded;
// - only on the phone but synced before: deleted on another phone -> removed here;
// - only on the server: added on another phone -> kept.
// Deletions made while offline are remembered and sent at the next sync.

import { getSession } from './auth'
import { loadFields, saveFields, setFieldChangeHandler } from './storage'

const BASE = import.meta.env.VITE_API_BASE ?? ''
const SYNCED_KEY = 'fn.synced.v1' // per user: ids known to be on the server
const DELETED_KEY = 'fn.deleted.v1' // per user: ids deleted here, not yet confirmed by the server

function readSet(key, userId) {
  try { return new Set(JSON.parse(window.localStorage.getItem(`${key}.${userId}`) || '[]')) } catch { return new Set() }
}
function writeSet(key, userId, set) {
  try { window.localStorage.setItem(`${key}.${userId}`, JSON.stringify([...set])) } catch { /* storage full or blocked */ }
}

async function api(method, path, session, body) {
  const r = await fetch(`${BASE}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${session.token}` },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!r.ok) throw new Error(`${method} ${path}: ${r.status}`)
  return r.status === 204 ? null : r.json()
}

const signedIn = (session) => session && !session.guest && session.token

async function pushField(session, field) {
  await api('PUT', `/api/fields/${encodeURIComponent(field.id)}`, session, field)
  const synced = readSet(SYNCED_KEY, session.id)
  synced.add(field.id)
  writeSet(SYNCED_KEY, session.id, synced)
}

async function pushDelete(session, id) {
  await api('DELETE', `/api/fields/${encodeURIComponent(id)}`, session)
  const deleted = readSet(DELETED_KEY, session.id)
  deleted.delete(id)
  writeSet(DELETED_KEY, session.id, deleted)
  const synced = readSet(SYNCED_KEY, session.id)
  synced.delete(id)
  writeSet(SYNCED_KEY, session.id, synced)
}

// Every save / delete in the app goes to the server right away (if that fails, the next sync catches up)
setFieldChangeHandler((kind, field, userId) => {
  const session = getSession()
  if (!signedIn(session) || session.id !== userId) return
  if (kind === 'delete') {
    const deleted = readSet(DELETED_KEY, userId)
    deleted.add(field.id)
    writeSet(DELETED_KEY, userId, deleted)
    pushDelete(session, field.id).catch(() => { /* retried at next sync */ })
  } else {
    pushField(session, field).catch(() => { /* uploaded at next sync */ })
  }
})

const newer = (a, b) => String(a.updatedAt ?? '') > String(b.updatedAt ?? '')

/** Merge this phone's fields with the server's. Returns the merged list, or null if offline / not signed in. */
export async function syncFields(session) {
  if (!signedIn(session)) return null
  let remote
  try {
    remote = await api('GET', '/api/fields', session)
  } catch {
    return null // offline or session ended: keep using this phone's copy
  }
  const userId = session.id
  const local = loadFields(userId)
  const synced = readSet(SYNCED_KEY, userId)
  const deleted = readSet(DELETED_KEY, userId)
  const remoteById = new Map(remote.map((f) => [f.id, f]))
  const merged = new Map()

  for (const id of deleted) {
    remoteById.delete(id)
    pushDelete(session, id).catch(() => { /* try again next time */ })
  }
  for (const f of local) {
    const r = remoteById.get(f.id)
    if (r) merged.set(f.id, newer(f, r) ? f : r)
    else if (!synced.has(f.id)) merged.set(f.id, f) // new on this phone
    // else: removed on another phone
  }
  for (const r of remoteById.values()) if (!merged.has(r.id)) merged.set(r.id, r)

  const list = [...merged.values()].sort((a, b) => (newer(a, b) ? -1 : 1))
  for (const f of list) {
    const r = remoteById.get(f.id)
    if (!r || newer(f, r)) await pushField(session, f).catch(() => { /* next time */ })
  }
  // re-read: pushField() above added the ids it uploaded
  const nowSynced = readSet(SYNCED_KEY, userId)
  writeSet(SYNCED_KEY, userId, new Set([...nowSynced, ...remoteById.keys()].filter((id) => merged.has(id))))
  saveFields(list, userId)
  return list
}
