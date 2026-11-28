"""Sample fields: valid requests, listed by the API, and the warm-up fills the cache the app hits."""
import threading

from fastapi.testclient import TestClient

from app import samples
from app.main import app
from app.schemas import AnalyzeRequest, ReplayRequest


def test_every_sample_is_a_valid_analysis_request():
    assert samples.SAMPLES
    for s in samples.SAMPLES:
        if s.get("replay"):
            ReplayRequest(**samples.as_replay_request(s))
        else:
            AnalyzeRequest(**samples.as_request(s))
        assert set(s["name"]) == {"ur", "roman_ur", "en"}


def test_samples_endpoint_lists_them():
    r = TestClient(app).get("/api/samples")
    assert r.status_code == 200
    assert [s["id"] for s in r.json()["samples"]] == [s["id"] for s in samples.SAMPLES]


def test_warm_loop_analyses_each_sample_once_then_stops():
    seen, stop = [], threading.Event()

    # live samples: analysis + season-so-far replay; replay samples: their past-season replay
    expected = [c for s in samples.SAMPLES for c in ([s["crop"]] if s.get("replay") else [s["crop"], s["crop"]])]

    def fake_run(req):
        seen.append(req.crop)
        if len(seen) == len(expected):
            stop.set()

    samples.warm_loop(fake_run, fake_run, stop)
    assert seen == expected


def test_warm_loop_prepares_voice_after_each_live_analysis():
    stop, voiced = threading.Event(), []
    live = [s for s in samples.SAMPLES if not s.get("replay")]

    def fake_analyze(req):
        return {"crop": req.crop}

    def fake_replay(req):
        if len(voiced) == len(live):
            stop.set()

    samples.warm_loop(fake_analyze, fake_replay, stop, after_analyze=voiced.append)
    assert voiced == [{"crop": s["crop"]} for s in live]
