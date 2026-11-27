"""The Vercel website (any of its deployment addresses) may call the API from the browser; other sites may not."""
import importlib
import re

from app import config


def test_vercel_pattern_matches_only_our_project():
    pattern = r"https://(fasal-nigehbaan|fieldsight)(-[a-z0-9-]+)?\.vercel\.app"
    ok = ["https://fasal-nigehbaan.vercel.app", "https://fieldsight.vercel.app", "https://fieldsight-git-main-ahk.vercel.app", "https://fasal-nigehbaan-git-main-ahk.vercel.app",
          "https://fasal-nigehbaan-4f3k2l1.vercel.app"]
    bad = ["https://evil.vercel.app", "https://fieldsightx.vercel.app", "https://fasal-nigehbaan.vercel.app.evil.com", "http://fasal-nigehbaan.vercel.app"]
    assert all(re.fullmatch(pattern, o) for o in ok)
    assert not any(re.fullmatch(pattern, o) for o in bad)


def test_api_sends_cors_header_for_allowed_pattern(monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("CORS_ORIGIN_REGEX", r"https://(fasal-nigehbaan|fieldsight)(-[a-z0-9-]+)?\.vercel\.app")
    importlib.reload(config)
    from app import main
    importlib.reload(main)
    try:
        c = TestClient(main.app)
        for site in ("https://fasal-nigehbaan.vercel.app", "https://fieldsight.vercel.app"):
            good = c.get("/api/live", headers={"Origin": site})
            assert good.headers.get("access-control-allow-origin") == site
        evil = c.get("/api/live", headers={"Origin": "https://evil.vercel.app"})
        assert "access-control-allow-origin" not in evil.headers
    finally:
        monkeypatch.delenv("CORS_ORIGIN_REGEX")
        importlib.reload(config)
        importlib.reload(main)
