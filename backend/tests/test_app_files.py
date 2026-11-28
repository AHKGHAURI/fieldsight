"""The built frontend must never be served from a stale browser cache (old app after a rebuild)."""
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app

pytestmark = pytest.mark.skipif(not (config.FRONTEND_DIST / "index.html").is_file(),
                                reason="frontend not built (npm run build)")


def test_index_is_revalidated_every_visit():
    r = TestClient(app).get("/")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-cache"


def test_hashed_assets_cached_long():
    asset = next((config.FRONTEND_DIST / "assets").glob("*.js"))
    r = TestClient(app).get(f"/assets/{asset.name}")
    assert r.status_code == 200
    assert "immutable" in r.headers["cache-control"]


def test_api_routes_not_affected():
    r = TestClient(app).get("/api/live")
    assert r.status_code == 200
    assert r.headers.get("cache-control") != "public, max-age=31536000, immutable"
