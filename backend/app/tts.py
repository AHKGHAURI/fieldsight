"""Engine 5 (voice): advice text -> spoken audio (WAV) with Gemini text-to-speech.

Browsers on many phones have no Urdu voice, so audio is made on the server. Audio is cached by
(model, voice, text): the same advice is only synthesised once (also gives "pre-generated" demo audio).
"""
import base64
import hashlib
import io
import logging
import re
import wave
from pathlib import Path

import httpx

from . import config
from .cache import _atomic_write

log = logging.getLogger(__name__)

# Only the advice text is sent: no instruction or style prompt. An English instruction in front of
# the text ("Read this Urdu farming advice slowly...") was sometimes spoken aloud by the voice model.
CACHE_VERSION = "v2"  # v1 audio could contain that spoken English instruction


class TTSError(RuntimeError):
    """No provider could synthesise the text."""


def pcm_to_wav(pcm: bytes, rate: int = 24000, channels: int = 1, sample_width: int = 2) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(sample_width)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def to_wav(data: bytes, mime: str) -> bytes:
    """Gemini returns either a WAV file or raw 16-bit PCM ('audio/L16;codec=pcm;rate=24000')."""
    if data[:4] == b"RIFF":
        return data
    if "l16" in mime.lower() or "pcm" in mime.lower():
        m = re.search(r"rate=(\d+)", mime)
        return pcm_to_wav(data, rate=int(m.group(1)) if m else 24000)
    raise TTSError(f"Unexpected audio format: {mime}")


def request_body(text: str) -> dict:
    return {
        "contents": [{"parts": [{"text": text}]}],  # the advice only, nothing else is spoken
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": config.TTS_VOICE}}},
        },
    }


def _gemini(model: str, text: str, lang: str) -> bytes:
    body = request_body(text)
    r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                   json=body, headers={"x-goog-api-key": config.GEMINI_API_KEY}, timeout=config.TTS_TIMEOUT_S)
    r.raise_for_status()
    inline = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    return to_wav(base64.b64decode(inline["data"]), inline.get("mimeType", ""))


def available() -> bool:
    return bool(config.GEMINI_API_KEY)


def _cache_path(model_list: list[str], text: str, lang: str) -> Path:
    key = hashlib.sha1(f"{CACHE_VERSION}|{'|'.join(model_list)}|{config.TTS_VOICE}|{lang}|{text}".encode()).hexdigest()
    return Path(config.CACHE_DIR) / "tts" / f"{key}.wav"


def synthesize(text: str, lang: str, call=None) -> tuple[bytes, str, bool]:
    """Return (wav bytes, model used, from_cache). Tries each configured model in order."""
    text = " ".join(text.split())
    if not text:
        raise TTSError("Empty text")
    if len(text) > config.TTS_MAX_CHARS:
        raise TTSError(f"Text too long ({len(text)} > {config.TTS_MAX_CHARS} characters)")
    path = _cache_path(config.TTS_MODELS, text, lang)
    if path.exists():
        return path.read_bytes(), "cache", True

    call = call or _gemini
    errors = []
    for model in config.TTS_MODELS:
        try:
            wav = call(model, text, lang)
            _atomic_write(path, lambda f: f.write(wav))
            return wav, model, False
        except Exception as exc:  # quota, timeout, bad response: try the next model
            log.warning("TTS %s failed: %s", model, exc)
            errors.append(f"{model}: {type(exc).__name__}")
    raise TTSError("; ".join(errors))
