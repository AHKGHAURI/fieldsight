import sys
from pathlib import Path

# Make `app` importable when pytest runs from backend/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_signing_and_limits(monkeypatch):
    """Fixed signing key (never the real one in backend/cache) and a fresh rate limiter per test."""
    from app import health, ratelimit, signing
    monkeypatch.setattr(signing, "_key", b"test-signing-key")
    ratelimit.reset()
    health.clear_cache()
    yield
    ratelimit.reset()
    health.clear_cache()
