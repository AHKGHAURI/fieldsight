"""Running on Vercel: writable paths under /tmp, no background jobs, shipped sample data copied into the cache."""
import importlib
from pathlib import Path

from app import cache, config, samples
from app.geo import field_id, normalize_polygon


def test_vercel_mode_uses_tmp_and_turns_background_jobs_off(monkeypatch):
    for k in ("CACHE_DIR", "DB_PATH", "CACHE_PRUNE", "WARM_SAMPLES"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("VERCEL", "1")
    try:
        importlib.reload(config)
        assert config.ON_VERCEL
        assert str(config.CACHE_DIR).replace("\\", "/").startswith("/tmp/")
        assert str(config.DB_PATH).replace("\\", "/").startswith("/tmp/")
        assert not config.CACHE_PRUNE and not config.WARM_SAMPLES and config.SEED_CACHE
    finally:
        monkeypatch.delenv("VERCEL")
        importlib.reload(config)
    assert not config.ON_VERCEL and config.WARM_SAMPLES


def test_install_seed_copies_once_and_never_overwrites(tmp_path):
    seed = tmp_path / "seed"
    (seed / "scenes" / "abc").mkdir(parents=True)
    (seed / "scenes" / "abc" / "s1.npz").write_bytes(b"shipped")
    target = tmp_path / "cache"
    assert cache.install_seed(target, seed) == 1
    (target / "scenes" / "abc" / "s1.npz").write_bytes(b"newer")
    assert cache.install_seed(target, seed) == 0
    assert (target / "scenes" / "abc" / "s1.npz").read_bytes() == b"newer"


def test_shipped_seed_covers_every_sample_field():
    for s in samples.SAMPLES:
        fid = field_id(normalize_polygon(s["polygon"]))
        scenes = list((cache.SEED_DIR / "scenes" / fid).glob("*.npz"))
        assert len(scenes) >= 20, s["id"]
    assert list(Path(cache.SEED_DIR / "weather_past").glob("*.json"))


def test_pasted_keys_are_trimmed(monkeypatch):
    """A key pasted with a trailing newline made every Gemini call fail (invalid header value)."""
    monkeypatch.setenv("GEMINI_API_KEY", "  abc123\n")
    monkeypatch.setenv("ADVICE_SIGNING_KEY", "sig-key\r\n")
    try:
        importlib.reload(config)
        assert config.GEMINI_API_KEY == "abc123" and config.ADVICE_SIGNING_KEY == "sig-key"
    finally:
        monkeypatch.delenv("GEMINI_API_KEY")
        monkeypatch.delenv("ADVICE_SIGNING_KEY")
        importlib.reload(config)
