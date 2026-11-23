"""Signatures on advice text, so the voice endpoint only speaks advice this server wrote.

Without this, /api/tts would read any text (up to TTS_MAX_CHARS) aloud through the paid Gemini key.
Each advice text gets a short HMAC; /api/tts checks it. The key comes from ADVICE_SIGNING_KEY, or is
generated once and kept in the cache folder so signatures stay valid across restarts.
"""
import hashlib
import hmac
import secrets

from . import config

_key: bytes | None = None


def _signing_key() -> bytes:
    global _key
    if _key is None:
        if config.ADVICE_SIGNING_KEY:
            _key = config.ADVICE_SIGNING_KEY.encode()
        else:
            path = config.CACHE_DIR / "signing.key"
            try:
                _key = path.read_text(encoding="utf-8").strip().encode()
            except OSError:
                path.parent.mkdir(parents=True, exist_ok=True)
                value = secrets.token_hex(32)
                path.write_text(value, encoding="utf-8")
                _key = value.encode()
    return _key


def sign(text: str, lang: str) -> str:
    msg = f"{lang}\n{text}".encode()
    return hmac.new(_signing_key(), msg, hashlib.sha256).hexdigest()[:32]


def verify(text: str, lang: str, sig: str | None) -> bool:
    return bool(sig) and hmac.compare_digest(sign(text, lang), sig)


def sign_advice(advice: dict) -> dict:
    """Copy of an advice result with a `sig` next to each language's text (template or LLM wording)."""
    out = dict(advice)
    for lang, entry in advice.items():
        if isinstance(entry, dict) and isinstance(entry.get("text"), str):
            out[lang] = dict(entry, sig=sign(entry["text"], lang))
    return out
