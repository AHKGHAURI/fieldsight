"""Text-to-speech: offline tests with a fake provider (no network, no quota)."""
import io
import wave

import pytest
from fastapi.testclient import TestClient

from app import config, main, signing, tts


def fake_wav(seconds=0.5):
    return tts.pcm_to_wav(b"\x00\x00" * int(24000 * seconds))


@pytest.fixture(autouse=True)
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)


def test_pcm_is_wrapped_as_wav():
    wav = tts.to_wav(b"\x00\x00" * 24000, "audio/L16;codec=pcm;rate=24000")
    with wave.open(io.BytesIO(wav)) as w:
        assert w.getframerate() == 24000 and w.getnframes() == 24000 and w.getsampwidth() == 2


def test_wav_passes_through():
    wav = fake_wav()
    assert tts.to_wav(wav, "audio/wav") == wav


def test_unknown_format_rejected():
    with pytest.raises(tts.TTSError):
        tts.to_wav(b"ID3...", "audio/mpeg")


def test_only_the_advice_text_is_sent_to_the_voice():
    # Regression: an English instruction before the text was read aloud in the Urdu audio
    text = "اگلا پانی 4 دن بعد لگائیں۔"
    body = tts.request_body(text)
    assert body["contents"] == [{"parts": [{"text": text}]}]
    assert "systemInstruction" not in body


def test_cached_after_first_call():
    calls = []
    def call(model, text, lang):
        calls.append(model)
        return fake_wav()
    _, model, cached = tts.synthesize("کل پانی لگائیں", "ur", call=call)
    assert not cached and model == config.TTS_MODELS[0]
    _, model2, cached2 = tts.synthesize("کل   پانی لگائیں", "ur", call=call)  # whitespace normalised
    assert cached2 and model2 == "cache" and len(calls) == 1


def test_falls_back_to_second_model():
    def call(model, text, lang):
        if model == config.TTS_MODELS[0]:
            raise TimeoutError()
        return fake_wav()
    _, model, _ = tts.synthesize("Irrigate tomorrow.", "en", call=call)
    assert model == config.TTS_MODELS[1]


def test_all_models_failing_raises():
    def call(model, text, lang):
        raise TimeoutError()
    with pytest.raises(tts.TTSError):
        tts.synthesize("Irrigate tomorrow.", "en", call=call)


def test_too_long_rejected():
    with pytest.raises(tts.TTSError):
        tts.synthesize("x" * (config.TTS_MAX_CHARS + 1), "en", call=lambda *a: fake_wav())


def test_endpoint_returns_wav(monkeypatch):
    monkeypatch.setattr(main, "tts_available", lambda: True)
    monkeypatch.setattr(main, "synthesize", lambda text, lang: (fake_wav(), "fake-model", False))
    text = "کل پانی لگائیں"
    r = TestClient(main.app).post("/api/tts", json={"text": text, "lang": "ur", "sig": signing.sign(text, "ur")})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert r.content[:4] == b"RIFF" and r.headers["x-tts-model"] == "fake-model"


def test_endpoint_without_provider_is_503(monkeypatch):
    monkeypatch.setattr(main, "tts_available", lambda: False)
    body = {"text": "hi", "lang": "en", "sig": signing.sign("hi", "en")}
    assert TestClient(main.app).post("/api/tts", json=body).status_code == 503


def test_endpoint_rejects_unknown_language():
    assert TestClient(main.app).post("/api/tts", json={"text": "hi", "lang": "fr"}).status_code == 422


def test_endpoint_refuses_text_the_app_did_not_write(monkeypatch):
    # Without a valid signature the paid voice is never called (anyone could otherwise read any text aloud)
    called = []
    monkeypatch.setattr(main, "tts_available", lambda: True)
    monkeypatch.setattr(main, "synthesize", lambda text, lang: called.append(1) or (fake_wav(), "m", False))
    client = TestClient(main.app)
    assert client.post("/api/tts", json={"text": "any text", "lang": "en"}).status_code == 403
    assert client.post("/api/tts", json={"text": "any text", "lang": "en", "sig": "0" * 32}).status_code == 403
    # a signature for other text, or for the other language, does not carry over
    assert client.post("/api/tts", json={"text": "changed", "lang": "en", "sig": signing.sign("hi", "en")}).status_code == 403
    assert client.post("/api/tts", json={"text": "hi", "lang": "ur", "sig": signing.sign("hi", "en")}).status_code == 403
    assert called == []


def test_voice_is_rate_limited(monkeypatch):
    monkeypatch.setattr(main, "tts_available", lambda: True)
    monkeypatch.setattr(main, "synthesize", lambda text, lang: (fake_wav(), "m", True))
    monkeypatch.setitem(config.RATE_LIMITS, "tts", (3, 60))
    body = {"text": "hi", "lang": "en", "sig": signing.sign("hi", "en")}
    client = TestClient(main.app)
    assert [client.post("/api/tts", json=body).status_code for _ in range(3)] == [200, 200, 200]
    r = client.post("/api/tts", json=body)
    assert r.status_code == 429 and int(r.headers["retry-after"]) >= 1

