// Client for the FastAPI backend. In dev, Vite proxies /api to port 8000.
const BASE = import.meta.env.VITE_API_BASE ?? ''

async function request(path, options = {}) {
  const r = await fetch(`${BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(options.headers ?? {}) },
  })
  if (!r.ok) {
    let detail = `${r.status}`
    try {
      const body = await r.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
      /* not JSON */
    }
    throw new Error(detail)
  }
  return r.json()
}

export const getHealth = () => request('/api/health')

/** Full analysis. use_llm=false returns template advice quickly; call getAdvice() for LLM wording. */
export const analyze = (field, { useLlm = false } = {}) =>
  request('/api/analyze', {
    method: 'POST',
    body: JSON.stringify({
      polygon: field.polygon,
      crop: field.crop || null,
      sowing_date: field.sowingDate || null,
      soil: field.soil || 'loam',
      irrigations: field.irrigations ?? [],
      use_llm: useLlm,
    }),
  })

export const getAdvice = (facts) =>
  request('/api/advice', {
    method: 'POST',
    body: JSON.stringify({
      crop: facts.crop, days_after_sowing: facts.days_after_sowing, status: facts.status,
      confidence: facts.confidence, action: facts.action, reasons: facts.reasons,
    }),
  })

// Map overlay image in the chosen palette ('standard' or 'colorblind').
// Bump OVERLAY_STYLE when the overlay colours change: the images are cached for a day, so a new
// address makes browsers fetch the new colours (the backend ignores this parameter).
const OVERLAY_STYLE = 5
export const imageUrl = (path, palette = 'standard') => `${BASE}${path}&palette=${palette}&style=${OVERLAY_STYLE}`

/** Server text-to-speech (Gemini). Returns an audio Blob (WAV). */
export async function getSpeech(text, lang) {
  const r = await fetch(`${BASE}/api/tts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, lang }),
  })
  if (!r.ok) throw new Error(`tts ${r.status}`)
  return r.blob()
}
