"""Scenario tests for rules R1-R6, confidence and the template advice (build guide Phase 4)."""
import re
from datetime import date, timedelta

import pytest

from app.advisor import LANGS, build_advice, build_all
from app.rules import evaluate

TODAY = date(2026, 11, 20)


def iso(offset):
    return (TODAY + timedelta(days=offset)).isoformat()


def ndvi(values, last_offset=-2, step=5, n_pixels=380):
    """Clear scenes every `step` days ending `last_offset` days from TODAY."""
    series = []
    for i, v in enumerate(values):
        off = last_offset - step * (len(values) - 1 - i)
        series.append({"date": iso(off), "ndvi": v, "clear_fraction": 1.0, "status": "ok", "smoothed": v})
    return {"series": series, "summary": {"latest": {"date": iso(last_offset), "value": values[-1], "smoothed": values[-1]},
                                          "data_age_days": -last_offset, "trend_per_10d": 0.0}}


def zones(share=10.0, gap=0.05, location="north-west", n_pixels=380):
    return {"available": True, "n_pixels": n_pixels,
            "weak_zone": {"share_pct": share, "gap_vs_rest": gap, "location": location, "mean_ndvi": 0.4}}


def wb(days_until=None, now=False, stage="mid-season", depth=50, assumed=False):
    irrigate_by = iso(0) if now else (iso(days_until) if days_until is not None else None)
    return {"irrigate_now": now, "days_until_irrigation": 0 if now else days_until, "irrigate_by": irrigate_by,
            "suggested_depth_mm": depth, "stage": stage, "days_after_sowing": 60,
            "start": {"start_assumed": assumed}}


def weather(rain_by_offset=None):
    rain_by_offset = rain_by_offset or {}
    daily = [{"date": iso(o), "rain": rain_by_offset.get(o, 0.0)} for o in range(-3, 7)]
    return {"daily": daily, "next_3d": {"rain_mm": sum(rain_by_offset.get(o, 0) for o in range(3)), "et0_mm": 7.0}}


def run(n=None, z=None, w=None, wth="default", crop="wheat"):
    return evaluate(TODAY, "f1", crop, n if n is not None else ndvi([0.6, 0.62]),
                    z if z is not None else zones(), w, weather() if wth == "default" else wth)


def codes(facts):
    return [r["code"] for r in facts["reasons"]]


# ---- the 10+ scenarios ------------------------------------------------------------------------

def test_1_healthy_no_rule_fires():
    f = run(w=wb(days_until=None))
    assert f["status"] == "green" and f["confidence"] == "high"
    assert "healthy" in codes(f) and f["action"] == "no_irrigation_this_week"


def test_2_hot_dry_irrigation_due_in_2_days():
    f = run(w=wb(days_until=2))
    assert f["status"] == "yellow" and f["action"] == "irrigate_soon" and f["suggested_depth_mm"] == 50


def test_3_beyond_raw_is_red():
    f = run(w=wb(now=True))
    assert f["status"] == "red" and f["action"] == "irrigate_now"


def test_4_irrigation_after_3_days_stays_green():
    f = run(w=wb(days_until=5))
    assert f["status"] == "green" and f["action"] == "irrigate_later" and f["suggested_depth_mm"] is None


def test_5_rain_expected_delays_irrigation():
    f = run(w=wb(days_until=1), wth=weather({0: 4.0, 1: 12.0}))
    assert f["action"] == "wait_for_rain" and f["status"] == "yellow" and "rain_expected" in codes(f)


def test_6_light_rain_does_not_delay():
    f = run(w=wb(days_until=1), wth=weather({1: 6.0, 2: 30.0}))  # 30 mm is on day 3: outside the 2-day window
    assert f["action"] == "irrigate_soon"


def test_7_stale_image_lowers_confidence():
    f = run(n=ndvi([0.6, 0.6], last_offset=-14), w=wb())
    assert f["confidence"] == "low" and "stale_image" in codes(f) and f["data_age_days"] == 14


def test_8_stress_drop_adds_reason_and_yellow():
    f = run(n=ndvi([0.65, 0.52]), w=wb())
    assert f["status"] == "yellow" and "vigour_falling" in codes(f)


def test_9_stress_plus_irrigation_due_raises_to_red():
    f = run(n=ndvi([0.65, 0.52]), w=wb(days_until=2))
    assert f["status"] == "red"


def test_10_drop_in_ripening_stage_is_normal():
    f = run(n=ndvi([0.65, 0.40]), w=wb(stage="late-season"))
    assert "vigour_falling" not in codes(f) and f["status"] == "green"


def test_11_drop_between_scenes_too_close_is_ignored():
    f = run(n=ndvi([0.65, 0.52], step=3), w=wb())
    assert "vigour_falling" not in codes(f)


def test_12_uneven_field_reports_location():
    f = run(z=zones(share=30.0, gap=0.2, location="north-west"), w=wb())
    assert f["status"] == "yellow" and f["weak_zone"] == {"share_pct": 30.0, "location": "north-west"}


def test_13_small_weak_zone_is_not_reported():
    f = run(z=zones(share=20.0, gap=0.3), w=wb())
    assert "weak_zone" not in codes(f) and f["weak_zone"] is None


def test_14_no_sowing_date_medium_confidence():
    f = run(w=None, crop=None)
    assert f["confidence"] == "medium" and "need_crop_info" in codes(f) and f["action"] is None


def test_15_unknown_irrigation_history_low_confidence():
    f = run(w=wb(now=True, assumed=True))
    assert f["confidence"] == "low" and "tell_last_irrigation" in codes(f)


def test_16_no_clear_image():
    f = run(n={"series": [], "summary": {"latest": None, "data_age_days": None, "trend_per_10d": None}},
            z={"available": False}, w=wb())
    assert f["confidence"] == "low" and "no_clear_image" in codes(f) and f["ndvi_latest"] is None


# ---- advice text ------------------------------------------------------------------------------

def _numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text))


@pytest.mark.parametrize("scenario", [
    lambda: run(w=wb(days_until=2)),
    lambda: run(w=wb(now=True, assumed=True)),
    lambda: run(w=wb(days_until=1), wth=weather({1: 12.5})),
    lambda: run(n=ndvi([0.65, 0.52], last_offset=-12), z=zones(30.0, 0.2, "scattered"), w=wb(days_until=2)),
    lambda: run(w=None, crop=None),
])
@pytest.mark.parametrize("lang", LANGS)
def test_advice_uses_only_numbers_from_facts(scenario, lang):
    facts = scenario()
    allowed = set()
    for r in facts["reasons"]:
        for k, v in r.items():
            if isinstance(v, (int, float)):
                allowed |= {f"{v:g}", str(round(v))}
            if k == "date":
                allowed.add(str(date.fromisoformat(v).day))
    if facts["days_after_sowing"] is not None:
        allowed.add(str(facts["days_after_sowing"]))
    advice = build_advice(facts, lang)
    assert _numbers(advice["text"]) <= allowed, (advice["text"], allowed)


def test_wait_for_rain_does_not_also_say_irrigate():
    facts = run(w=wb(days_until=1), wth=weather({0: 15.0}))
    en = build_advice(facts, "en")["text"]
    assert "wait before irrigating" in en and "Irrigate" not in en


def test_english_example_reads_naturally():
    en = build_advice(run(w=wb(days_until=2), z=zones(30.0, 0.2, "north-west")), "en")["text"]
    assert en == ("Your crop needs attention. Wheat, 60 days after sowing. Irrigate within 2 days (by 22 November), "
                  "about 50 mm. The north-west part of the field looks weaker (about 30%). Go and check it. "
                  "Confidence: high.")


def test_roman_urdu_sentence_starts_capitalised():
    ru = build_advice(run(w=wb(days_until=2)), "roman_ur")["text"]
    assert "Gandum, buwai ko 60 din." in ru


def test_urdu_text_is_urdu_and_short():
    adv = build_all(run(w=wb(days_until=2), z=zones(30.0, 0.2, "north-west")))
    assert adv["source"] == "template"
    ur = adv["ur"]["text"]
    assert "پانی" in ur and "نومبر" in ur and "شمال مغربی" in ur
    assert 15 <= len(ur.split()) <= 80  # build guide: about 40-70 words


def test_unknown_history_asks_instead_of_red_alarm():
    """No irrigation logged since sowing and the model ran dry in the past: ask, don't alarm."""
    w = wb(now=True)
    w["start"]["history_unknown"] = True
    f = run(w=w)
    assert f["status"] == "green" and f["action"] == "ask_last_irrigation"
    assert f["confidence"] == "low" and f["irrigate_by"] is None and f["suggested_depth_mm"] is None
    assert "ask_last_irrigation" in codes(f) and "irrigate_now" not in codes(f)
    for lang in LANGS:
        assert build_advice(f, lang)["text"]


def test_unknown_history_still_flags_crop_stress():
    w = wb(now=True)
    w["start"]["history_unknown"] = True
    f = run(n=ndvi([0.7, 0.72, 0.5]), w=w)
    assert f["status"] == "yellow" and "vigour_falling" in codes(f)


def test_vigour_drop_right_after_sowing_is_ignored():
    """In the first stage NDVI shows the previous crop and land preparation, not this crop."""
    f = run(n=ndvi([0.7, 0.72, 0.5]), w=wb(days_until=None, stage="initial"))
    assert "vigour_falling" not in codes(f)
