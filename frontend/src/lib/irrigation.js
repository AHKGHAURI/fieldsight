// Irrigation events kept on the field: [{ date: 'YYYY-MM-DD', depth_mm: null }].
// depth_mm null = "soil refilled" (the backend's soil-water model resets to full that day).
// The field form's "last irrigation" answer is marked fromForm so editing it replaces, not adds.

/** Date given in the field form (or ''). */
export const formIrrigation = (field) => (field.irrigations ?? []).find((e) => e.fromForm)?.date ?? ''

/** Set or clear the form's "last irrigation" date. */
export function setFormIrrigation(field, date) {
  const rest = (field.irrigations ?? []).filter((e) => !e.fromForm)
  return { ...field, irrigations: date ? [...rest, { date, depth_mm: null, fromForm: true }] : rest }
}

/** Add one irrigation day (ignored if that day is already logged). */
export function addIrrigation(field, date) {
  const list = field.irrigations ?? []
  if (list.some((e) => e.date === date)) return field
  return { ...field, irrigations: [...list, { date, depth_mm: null }] }
}

/** What the API accepts (drops app-only keys). */
export const forApi = (irrigations) => (irrigations ?? []).map(({ date, depth_mm }) => ({ date, depth_mm: depth_mm ?? null }))
