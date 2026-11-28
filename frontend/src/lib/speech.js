// Speaking the advice.
// 1. Server voice (Gemini TTS): works on every phone, including Urdu. Audio is cached per text.
// 2. Fallback: the browser's own voice (often has no Urdu).
import { getSpeech } from './api'

const audioCache = new Map() // `${lang}|${text}` -> object URL
let current = null // playing HTMLAudioElement

function voices() {
  return window.speechSynthesis?.getVoices?.() ?? []
}

function voicesReady() {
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
  return all.find((v) => /^en-(IN|PK)/i.test(v.lang)) ?? all.find((v) => v.lang?.startsWith('en')) ?? null
}

async function speakBrowser(text, lang, onEnd) {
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

/**
 * Speak text in 'ur' or 'en'. Returns 'server' | 'browser' | false (no voice available).
 * onEnd is called when playback finishes or fails. sig: the advice's signature for the server voice
 * (without it the server refuses and the browser voice is used instead).
 */
export async function speak(text, lang, { onEnd, sig } = {}) {
  stopSpeaking()
  const key = `${lang}|${text}`
  try {
    let url = audioCache.get(key)
    if (!url) {
      url = URL.createObjectURL(await getSpeech(text, lang, sig))
      audioCache.set(key, url)
    }
    const audio = new Audio(url)
    current = audio
    audio.onended = () => { if (current === audio) current = null; onEnd?.() }
    audio.onerror = () => { if (current === audio) current = null; onEnd?.() }
    await audio.play()
    return 'server'
  } catch {
    return (await speakBrowser(text, lang, onEnd)) ? 'browser' : false
  }
}

export function stopSpeaking() {
  if (current) {
    current.pause()
    current = null
  }
  window.speechSynthesis?.cancel()
}
