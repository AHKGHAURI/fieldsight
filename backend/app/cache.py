"""File cache.

- Scene cache: per field + satellite scene. A past scene never changes, so it is read from the internet once.
- Daily cache: whole analysis response per field + request + date ("analysed today -> return stored").
"""
import json
import os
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