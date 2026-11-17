"""Health endpoint tests. External services are replaced with fakes so tests run offline."""
from fastapi.testclient import TestClient

from app import health
from app.main import app


def _fake(status):
    return lambda: {"status": status}


def test_all_core_ok(monkeypatch):
    monkeypatch.setattr(health, "CHECKS", {"satellite": _fake("ok"), "weather": _fake("ok"),
                                           "llm": _fake("fallback"), "tts": _fake("fallback")})
    r = TestClient(app).get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"  # missing LLM/TTS keys must not degrade core status
    assert set(body["providers"]) == {"satellite", "weather", "llm", "tts"}


def test_satellite_down_is_degraded():
    out = health.run_checks({"satellite": _fake("down"), "weather": _fake("ok")})
    assert out["status"] == "degraded"


def test_failing_http_check_reports_down(monkeypatch):
    def boom(*a, **k):
        raise ConnectionError("no network")
    monkeypatch.setattr(health.httpx, "get", boom)
    assert health.check_weather() == {"status": "down", "error": "ConnectionError"}
