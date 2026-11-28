"""File cache.

- Scene cache: per field + satellite scene. A past scene never changes, so it is read from the internet once.
- Daily cache: whole analysis response per field + request + date ("analysed today -> return stored").
"""
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

import numpy as np


def _atomic_write(path: Path, write_fn) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            write_fn(f)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


class SceneCache:
    def __init__(self, root: Path):
        self.root = Path(root) / "scenes"

    def _path(self, field_id: str, scene_id: str) -> Path:
        return self.root / field_id / f"{scene_id}.npz"

    def get(self, field_id: str, scene_id: str) -> tuple[dict, np.ndarray | None] | None:
        path = self._path(field_id, scene_id)
        if not path.exists():
            return None
        try:
            with np.load(path, allow_pickle=False) as data:
                meta = json.loads(str(data["meta"]))
                arr = data["ndvi"] if data["ndvi"].size else None
                return meta, (arr.copy() if arr is not None else None)
        except (OSError, ValueError, KeyError):
            return None  # corrupt entry: treat as a miss, it will be rewritten

    def find_by_date(self, field_id: str, day: str) -> tuple[dict, np.ndarray | None] | None:
        """Cached scene for a field on a date (YYYY-MM-DD) that has NDVI pixels, if any."""
        folder = self.root / field_id
        if not folder.is_dir():
            return None
        for path in sorted(folder.glob("*.npz")):
            hit = self.get(field_id, path.stem)
            if hit and hit[0].get("date") == day and hit[1] is not None:
                return hit
        return None

    def put(self, field_id: str, scene_id: str, meta: dict, ndvi: np.ndarray | None) -> None:
        arr = ndvi.astype("float32") if ndvi is not None else np.empty(0, dtype="float32")
        _atomic_write(self._path(field_id, scene_id),
                      lambda f: np.savez_compressed(f, ndvi=arr, meta=np.array(json.dumps(meta))))


class TTLCache:
    """JSON values that expire after `ttl_s` seconds."""

    subdir = "ttl"

    def __init__(self, root: Path, ttl_s: float):
        self.root = Path(root) / self.subdir
        self.ttl_s = ttl_s

    def _path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def get(self, key: str, now: float | None = None):
        now = time.time() if now is None else now
        try:
            data = json.loads(self._path(key).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if now - data.get("saved_at", 0) > self.ttl_s:
            return None
        return data["items"]

    def put(self, key: str, items, now: float | None = None) -> None:
        payload = {"saved_at": time.time() if now is None else now, "items": items}
        data = json.dumps(payload).encode("utf-8")
        _atomic_write(self._path(key), lambda f: f.write(data))


class SearchCache(TTLCache):
    """Catalogue search results per field (new scenes arrive every few days)."""

    subdir = "search"


class WeatherCache(TTLCache):
    """Weather per location (forecasts update a few times a day)."""

    subdir = "weather"


class PastWeatherCache(TTLCache):
    """Weather for windows entirely in the past (Season Replay): observed values never change, keep it long."""

    subdir = "weather_past"


class AdviceCache(TTLCache):
    """LLM-rewritten advice keyed by the facts payload (deterministic; reused for a day)."""

    subdir = "advice"


class DailyCache:
    def __init__(self, root: Path):
        self.root = Path(root) / "daily"

    def _path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def get(self, key: str) -> dict | None:
        try:
            return json.loads(self._path(key).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def put(self, key: str, value: dict) -> None:
        data = json.dumps(value).encode("utf-8")
        _atomic_write(self._path(key), lambda f: f.write(data))

# ---- housekeeping --------------------------------------------------------------------------------
# Nothing above ever deletes, so the cache would grow forever. prune() removes entries by age (file
# modification time), with limits set by how costly each kind is to rebuild. Never touches signing.key.

DAY = 86400
PRUNE_RULES = {          # sub-folder -> max age in seconds
    "daily": 7 * DAY,    # whole analyses: only today's is ever used
    "search": 2 * DAY,   # expire within hours anyway
    "weather": 2 * DAY,
    "weather_past": 60 * DAY,  # observed past seasons never change
    "advice": 2 * DAY,   # LLM wording: reused for a day
    "tts": 30 * DAY,     # voice audio: costs money to make again, keep longer
}
SCENE_FIELD_MAX_AGE = 400 * DAY  # a field's scenes, once none was added for this long (Season Replay limit)
TMP_MAX_AGE = DAY                # half-written files left by a crash


def prune(root: Path, now: float | None = None) -> dict:
    """Delete old cache entries under `root`. Returns {sub-folder: files removed}."""
    now = time.time() if now is None else now
    root = Path(root)
    removed: dict[str, int] = {}

    def drop(path: Path, kind: str) -> None:
        try:
            path.unlink()
            removed[kind] = removed.get(kind, 0) + 1
        except OSError:
            pass  # in use or already gone: try again next time

    for sub, max_age in PRUNE_RULES.items():
        folder = root / sub
        if folder.is_dir():
            for f in folder.iterdir():
                if f.is_file() and now - f.stat().st_mtime > max_age:
                    drop(f, sub)

    scenes = root / "scenes"
    if scenes.is_dir():
        for field_dir in scenes.iterdir():
            files = [f for f in field_dir.glob("*") if f.is_file()] if field_dir.is_dir() else []
            if files and now - max(f.stat().st_mtime for f in files) > SCENE_FIELD_MAX_AGE:
                for f in files:
                    drop(f, "scenes")
                try:
                    field_dir.rmdir()
                except OSError:
                    pass

    if root.is_dir():
        for f in root.rglob("*.tmp"):
            if now - f.stat().st_mtime > TMP_MAX_AGE:
                drop(f, "tmp")
    return removed


SEED_DIR = Path(__file__).parent / "data" / "seed"


def install_seed(cache_dir: Path, seed_dir: Path = SEED_DIR) -> int:
    """Copy shipped cache files (the sample fields' satellite scenes and past-season weather) into the cache.

    On hosts without a lasting disk (Vercel) this makes "Try a sample field" fast on a fresh instance: the
    satellite images are already there, only the quick STAC search and weather calls remain. Files already in
    the cache are never overwritten. Returns how many files were copied.
    """
    if not seed_dir.is_dir():
        return 0
    copied = 0
    for src in seed_dir.rglob("*"):
        if not src.is_file():
            continue
        dst = Path(cache_dir) / src.relative_to(seed_dir)
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)  # keeps the file time, so TTL checks see the original age
        copied += 1
    return copied
