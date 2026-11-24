from fastapi.testclient import TestClient

from app import main

FACTS = {"crop": "wheat", "days_after_sowing": 28, "status": "yellow", "confidence": "medium",
         "action": "irrigate_soon",
         "reasons": [{"code": "irrigate_soon", "days": 2, "date": "2026-11-22", "depth_mm": 50}]}


def test_advice_endpoint_template_when_no_llm(monkeypatch):
    monkeypatch.setattr(main, "llm_providers", lambda: [])
    r = TestClient(main.app).post("/api/advice", json=FACTS)
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "template"
    assert "22 November" in body["en"]["text"] and "50 mm" in body["en"]["text"]


def test_advice_endpoint_rejects_bad_status():
    r = TestClient(main.app).post("/api/advice", json=dict(FACTS, status="purple"))
    assert r.status_code == 422


def test_advice_endpoint_skips_reason_missing_numbers(monkeypatch):
    monkeypatch.setattr(main, "llm_providers", lambda: [])
    r = TestClient(main.app).post("/api/advice", json=dict(FACTS, reasons=[{"code": "irrigate_soon"}]))
    assert r.status_code == 200 and "Irrigate" not in r.json()["en"]["text"]


import pytest  # noqa: E402


@pytest.mark.parametrize("providers", [[], [("fake", lambda p: {})]])
def test_advice_endpoint_rejects_unknown_reason(monkeypatch, providers):
    monkeypatch.setattr(main, "llm_providers", lambda: providers)
    r = TestClient(main.app).post("/api/advice", json=dict(FACTS, reasons=[{"code": "buy_pesticide"}]))
    assert r.status_code == 422


def test_advice_texts_come_signed_for_the_voice(monkeypatch):
    # Each language's text carries the signature /api/tts asks for; the wording itself is unchanged
    from app import signing
    monkeypatch.setattr(main, "llm_providers", lambda: [])  # offline: never call a real LLM in tests
    body = TestClient(main.app).post("/api/advice", json=FACTS).json()
    for lang in ("ur", "roman_ur", "en"):
        assert signing.verify(body[lang]["text"], lang, body[lang]["sig"])


def test_rate_limit_key_cannot_be_faked_behind_a_proxy(monkeypatch):
    """The client's own X-Forwarded-For entries are ignored; the proxy's (rightmost) entry is used."""
    from types import SimpleNamespace

    from app import config, ratelimit

    def req(xff):
        return SimpleNamespace(headers={"x-forwarded-for": xff}, client=SimpleNamespace(host="10.0.0.1"))

    monkeypatch.setattr(config, "TRUST_PROXY", True)
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 1)
    assert ratelimit.client_key(req("1.2.3.4, 203.0.113.7")) == "203.0.113.7"   # faked first entry ignored
    assert ratelimit.client_key(req("203.0.113.7")) == "203.0.113.7"
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 2)
    assert ratelimit.client_key(req("1.2.3.4, 203.0.113.7, 10.1.1.1")) == "203.0.113.7"
    monkeypatch.setattr(config, "TRUST_PROXY", False)
    assert ratelimit.client_key(req("1.2.3.4")) == "10.0.0.1"
