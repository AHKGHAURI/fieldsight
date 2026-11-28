// Field diary: one small dated entry per field per day, saved on the field itself (so it syncs to
// other phones with the field). Each check (analysis) adds today's entry; a second check the same
// day replaces it. Entries remember the crop and sowing date, so a new season starts a new group.
//
// Short keys keep the field small (the server allows 50 KB per field): ~150 bytes x 120 days.

export const MAX_ENTRIES = 120

/** Today's entry from the analysis facts. */
export function makeEntry(facts, field, day) {
  return {
    d: day,
    s: facts.status,
    c: facts.confidence,
    a: facts.action ?? null,
    by: facts.irrigate_by ?? null,
    mm: facts.suggested_depth_mm ?? null,
    n: facts.ndvi_latest?.value ?? null,
    nd: facts.ndvi_latest?.date ?? null,
    das: facts.days_after_sowing ?? null,
    wz: facts.weak_zone?.share_pct ?? null,
    crop: field.crop || null,
    sow: field.sowingDate || null,
  }
}

/** Add (or replace) the entry for its day; newest first, capped. */
export function addEntry(history, entry) {
  return [entry, ...(history ?? []).filter((e) => e.d !== entry.d)]
    .sort((a, b) => (a.d < b.d ? 1 : a.d > b.d ? -1 : 0))
    .slice(0, MAX_ENTRIES)
}

const seasonKey = (e) => `${e.crop ?? ''}|${e.sow ?? ''}`

/** Group entries (newest first) into seasons by crop + sowing date; the current season comes first. */
export function seasons(history, field) {
  const current = seasonKey({ crop: field.crop || null, sow: field.sowingDate || null })
  const groups = new Map()
  for (const e of history ?? []) {
    const k = seasonKey(e)
    if (!groups.has(k)) groups.set(k, { key: k, crop: e.crop, sow: e.sow, current: k === current, entries: [] })
    groups.get(k).entries.push(e)
  }
  return [...groups.values()].sort((a, b) => Number(b.current) - Number(a.current))
}

/** Last `days` calendar days ending today, each with that day's status (or null). Oldest first. */
export function statusStrip(entries, today, days = 30) {
  const byDay = new Map(entries.map((e) => [e.d, e.s]))
  const [y, m, d] = today.split('-').map(Number)
  const out = []
  for (let i = days - 1; i >= 0; i--) {
    const dt = new Date(y, m - 1, d - i)
    const p = (n) => String(n).padStart(2, '0')
    const iso = `${dt.getFullYear()}-${p(dt.getMonth() + 1)}-${p(dt.getDate())}`
    out.push({ d: iso, s: byDay.get(iso) ?? null })
  }
  return out
}
