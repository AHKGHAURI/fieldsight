// Browser text-to-speech (Web Speech API). Placeholder until a server TTS provider is chosen:
// many phones have no Urdu voice, so callers must handle `false` (no suitable voice).

function voices() {
  return window.speechSynthesis?.getVoices?.() ?? []
}

/** Voices load asynchronously in some browsers. */
export function voicesReady() {
  return new Promise((resolve) => {
    if (!window.speechSynthesis) return resolve([])
    const v = voices()
    if (v.length) return resolve(v)
    window.speechSynthesis.onvoiceschanged = () => resolve(voices())
    setTimeout(() => resolve(voices()), 1500)
  })
}

function pickVoice(all, lang) {
  if (lang === 'ur') return all.find((v) => v.lang?.toLowerCase().startsWith('ur')) ?? null
  // Roman Urdu and English: an English voice (South Asian accent preferred)
  return all.find((v) => /^en-(IN|PK)/i.test(v.lang)) ?? all.find((v) => v.lang?.startsWith('en')) ?? null
}

/** Speak text; returns false if there is no suitable voice. */
export async function speak(text, lang, { onEnd } = {}) {
  if (!window.speechSynthesis) return false
  const voice = pickVoice(await voicesReady(), lang)
  if (!voice) return false
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.voice = voice
  u.lang = voice.lang
  u.rate = 0.9
  u.onend = () => onEnd?.()
  u.onerror = () => onEnd?.()
  window.speechSynthesis.speak(u)
  return true
}

export function stopSpeaking() {
  window.speechSynthesis?.cancel()
}
