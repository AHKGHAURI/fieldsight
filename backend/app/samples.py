"""Sample fields ("Try a sample field") and keeping their analysis warm for demos.

A new field's first analysis reads months of satellite scenes from AWS us-west-2 and takes 40-60 s
from Pakistan. For the samples we run that analysis in the background at start-up and every few
hours, so tapping "Try a sample field" answers from the daily cache in under a second.
"""
import json
import logging
import threading
from pathlib import Path

log = logging.getLogger(__name__)

_FILE = Path(__file__).parent / "data" / "samples.json"
SAMPLES: list[dict] = json.loads(_FILE.read_text(encoding="utf-8"))["samples"]
WARM_EVERY_S = 3 * 3600  # the daily cache is per day; re-warming soon after midnight keeps it fresh


def as_request(sample: dict) -> dict:
    """The exact body the app sends for this sample (so the warmed cache entry is the one it hits)."""
    return {
        "polygon": sample["polygon"],
        "crop": sample["crop"],
        "sowing_date": sample["sowingDate"],
        "soil": sample["soil"],
        "irrigations": [{"date": e["date"], "depth_mm": e.get("depth_mm")} for e in sample["irrigations"]],
        "use_llm": False,
    }


def as_replay_request(sample: dict) -> dict:
    """The body the app sends for a replay sample's Season Replay (default habit interval and depth)."""
    return {"polygon": sample["polygon"], "crop": sample["crop"], "sowing_date": sample["sowingDate"],
            "soil": sample["soil"], "end_date": sample["replay"]["endDate"]}


def as_season_so_far_request(sample: dict) -> dict:
    """The body the dashboard's water-saved card sends: sowing to today, default habit and depth."""
    return {"polygon": sample["polygon"], "crop": sample["crop"], "sowing_date": sample["sowingDate"],
            "soil": sample["soil"]}


def warm_loop(analyze, replay, stop: threading.Event, after_analyze=None) -> None:
    """Analyse (or replay) every sample now and then every WARM_EVERY_S, until the server stops."""
    from .schemas import AnalyzeRequest, ReplayRequest

    while True:
        for s in SAMPLES:
            if stop.is_set():
                return
            try:
                if s.get("replay"):
                    replay(ReplayRequest(**as_replay_request(s)))
                else:
                    result = analyze(AnalyzeRequest(**as_request(s)))
                    if after_analyze:  # e.g. prepare the Urdu voice, so the first "Listen" plays at once
                        after_analyze(result)
                    # The dashboard's "water saved this season" card (a replay from sowing to today)
                    replay(ReplayRequest(**as_season_so_far_request(s)))
                log.info("sample %s warm", s["id"])
            except Exception:  # a failed warm-up must never affect the server
                log.exception("warming sample %s failed", s["id"])
        if stop.wait(WARM_EVERY_S):
            return
