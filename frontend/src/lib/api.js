// Thin client for the FastAPI backend. In dev, Vite proxies /api to port 8000.
const BASE = import.meta.env.VITE_API_BASE ?? ''

export async function getHealth() {
  const r = await fetch(`${BASE}/api/health`)
  if (!r.ok) throw new Error(`health ${r.status}`)
  return r.json()
}
