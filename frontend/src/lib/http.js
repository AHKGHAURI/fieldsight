// The one way the app talks to the backend. In dev, Vite proxies /api to port 8000; in production the backend
// address comes from VITE_API_BASE (e.g. an ngrok or Cloudflare tunnel in front of the demo PC).
//
// ngrok's free plan answers browser requests with a "You are about to visit…" warning page unless the request
// carries the `ngrok-skip-browser-warning` header. Every call goes through apiFetch so none can miss it
// (other hosts simply ignore the header). Images can't send headers, so they are fetched here too (blob URL).

export const BASE = import.meta.env.VITE_API_BASE ?? ''

const SKIP_WARNING = { 'ngrok-skip-browser-warning': '1' }

/** fetch() against the backend: `path` starts with /api/…; the skip-warning header is always added. */
export function apiFetch(path, options = {}) {
  return fetch(`${BASE}${path}`, { ...options, headers: { ...SKIP_WARNING, ...(options.headers ?? {}) } })
}

/** Load an image from the backend (with the header) and return a blob: URL; revoke it with URL.revokeObjectURL. */
export async function apiImageUrl(path, { signal } = {}) {
  const r = await apiFetch(path, { signal })
  if (!r.ok) throw new Error(`image ${r.status}`)
  const type = r.headers.get('content-type') || ''
  if (!type.startsWith('image/')) throw new Error(`not an image (${type})`) // e.g. a tunnel's warning page
  return URL.createObjectURL(await r.blob())
}
