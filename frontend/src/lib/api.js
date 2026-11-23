// Client for the FastAPI backend. In dev, Vite proxies /api to port 8000.
import { forApi } from './irrigation'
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
      irrigations: forApi(field.irrigations),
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

export const imageUrl = (path) => `${BASE}${path}`

/** Server text-to-speech (Gemini). Returns an audio Blob (WAV). `sig` is the signature the server sent
    with the advice text (advice[lang].sig): the voice only reads advice the server wrote. */
export async function getSpeech(text, lang, sig) {
  const r = await fetch(`${BASE}/api/tts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, lang, sig }),
  })
  if (!r.ok) throw new Error(`tts ${r.status}`)
  return r.blob()
}

/** Sample fields for "Try a sample field" (the server keeps them analysed, so they open instantly). */
export const getSamples = () => request('/api/samples').then((r) => r.samples ?? [])

/**
 * Season Replay: the season day by day with real weather, the app's advice vs irrigating every N days.
 * Leave everyDays / depthMm undefined for the crop's typical habit and a 75 mm flood (the cached default).
 */
export const replaySeason = ({ field, endDate, everyDays, depthMm }) =>
  request('/api/replay', {
    method: 'POST',
    body: JSON.stringify({
      polygon: field.polygon,
      crop: field.crop,
      sowing_date: field.sowingDate,
      soil: field.soil || 'loam',
      ...(endDate ? { end_date: endDate } : {}),
      ...(everyDays ? { every_days: everyDays } : {}),
      ...(depthMm ? { depth_mm: depthMm } : {}),
    }),
  })
