"""LLM wording guard: offline tests with fake providers (no network, no quota)."""
from app.advisor import allowed_numbers, numbers_in
from app.llm import build_advice_llm, check_text

FACTS = {
    "crop": "wheat", "days_after_sowing": 28, "status": "yellow", "confidence": "medium",
    "action": "irrigate_soon",
    "reasons": [{"code": "irrigate_soon", "days": 2, "date": "2026-11-22", "depth_mm": 50},
                {"code": "weak_zone", "share_pct": 27.4, "location": "north-west"}],
}
GOOD_EN = ("Please water your wheat within 2 days, by 22 November, about 50 mm. The north-west part of the field "
           "looks weaker, about 27 percent, so walk there and check the plants. Your wheat is 28 days old. "
           "We are fairly sure about this advice, confidence is medium.")
GOOD_RU = ("Apni gandum ko 2 din ke andar, 22 November tak, taqreeban 50 millimeter pani lagayein. Khet ka shumal "
           "maghribi hissa taqreeban 27 feesad kamzor hai, wahan ja kar dekhein. Gandum 28 din ki hai. Yaqeen darmiyana hai.")
GOOD_UR = ("اپنی گندم کو ۲ دن کے اندر، ۲۲ نومبر تک، تقریباً ۵۰ ملی میٹر پانی لگائیں۔ کھیت کا شمال مغربی حصہ تقریباً "
           "۲۷ فیصد کمزور ہے، وہاں جا کر دیکھیں۔ گندم ۲۸ دن کی ہے۔ یقین درمیانہ ہے۔")


def fake(out=None, exc=None, calls=None):
    def call(prompt):
        if calls is not None:
            calls.append(prompt)
        if exc:
            raise exc
        return out
    return call


def test_allowed_numbers_and_urdu_digits():
    allowed = allowed_numbers(FACTS)
    assert {"2", "22", "50", "27", "27.4", "28"} <= allowed
    assert numbers_in("۲۲ نومبر، ۵۰ ملی میٹر") == {"22", "50"}


def test_good_text_passes_all_languages():
    allowed = allowed_numbers(FACTS)
    assert check_text(GOOD_EN, "en", allowed) is None
    assert check_text(GOOD_RU, "roman_ur", allowed) is None
    assert check_text(GOOD_UR, "ur", allowed) is None


def test_invented_number_is_rejected():
    bad = GOOD_EN.replace("about 50 mm", "about 75 mm")
    assert "75" in check_text(bad, "en", allowed_numbers(FACTS))


def test_wrong_script_and_length_rejected():
    allowed = allowed_numbers(FACTS)
    assert check_text(GOOD_RU, "ur", allowed) == "not Urdu script"
    assert check_text(GOOD_UR, "en", allowed) == "contains Urdu script"
    assert "words" in check_text("Water soon.", "en", allowed)


def test_latin_month_in_urdu_rejected():
    # Seen live: Gemini wrote "20 November" in Latin letters inside the Urdu advice
    bad = GOOD_UR.replace("۲۲ نومبر", "22 November")
    assert check_text(bad, "ur", allowed_numbers(FACTS)) == "Latin letters in Urdu text"


def test_english_words_in_urdu_script_rejected():
    # Seen live: "کمزور پیچز" ("patches") inside the Urdu advice
    bad = GOOD_UR.replace("کمزور ہے", "کمزور پیچز ہیں")
    assert "English words in Urdu" in check_text(bad, "ur", allowed_numbers(FACTS))


def test_english_words_in_roman_urdu_rejected():
    bad = GOOD_RU.replace("wahan ja kar dekhein", "crop health check karein")
    assert "English word in Roman Urdu" in check_text(bad, "roman_ur", allowed_numbers(FACTS))


def test_normal_urdu_words_are_not_flagged():
    # Words that merely contain the letters of a blocked word must pass (e.g. پیچھے contains پیچ)
    ok = GOOD_UR.replace("وہاں جا کر دیکھیں", "پیچھے والے حصے میں جا کر دیکھیں")
    assert check_text(ok, "ur", allowed_numbers(FACTS)) is None


def test_templates_pass_the_pure_language_checks():
    from app.advisor import build_all
    from app.rules import evaluate  # noqa: F401  (facts shape as produced by the rules)
    adv = build_all(FACTS)
    allowed = allowed_numbers(FACTS)
    for lang in ("ur", "roman_ur"):
        assert check_text(adv[lang]["text"], lang, allowed) is None, adv[lang]["text"]


def test_uses_first_provider_when_valid():
    calls = []
    out = build_advice_llm(FACTS, [("gemini", fake({"ur": GOOD_UR, "roman_ur": GOOD_RU, "en": GOOD_EN}, calls=calls))])
    assert out["source"] == "gemini" and out["en"]["text"] == GOOD_EN
    assert "22 November" in calls[0] and "ONLY the information in FACTS" in calls[0]


def test_bad_language_falls_back_to_second_provider_then_template():
    gemini = fake({"ur": GOOD_UR, "roman_ur": GOOD_RU, "en": GOOD_EN.replace("50 mm", "60 mm")})
    groq = fake({"en": GOOD_EN.replace("50 mm", "65 mm")})  # also wrong -> template
    out = build_advice_llm(FACTS, [("gemini", gemini), ("groq", groq)])
    assert out["ur"]["source"] == "gemini" and out["roman_ur"]["source"] == "gemini"
    assert out["en"]["source"] == "template" and out["en"]["text"] == out["template"]["en"]
    assert out["source"] == "mixed"
    assert {r["provider"] for r in out["rejected"]} == {"gemini", "groq"}


def test_provider_errors_fall_back_to_template():
    out = build_advice_llm(FACTS, [("gemini", fake(exc=TimeoutError())), ("groq", fake(exc=ValueError("bad json")))])
    assert out["source"] == "template"
    assert all(out[lang]["text"] == out["template"][lang] for lang in ("ur", "roman_ur", "en"))


def test_prompt_has_no_colour_words_or_technical_values():
    calls = []
    facts = dict(FACTS, ndvi_latest={"value": 0.5914, "date": "2026-11-15"}, field_id="abc")
    build_advice_llm(facts, [("gemini", fake({}, calls=calls))])
    facts_part = calls[0].split("FACTS:")[1].split("REFERENCE WORDING")[0]
    assert "yellow" not in facts_part and "needs attention" in facts_part
    assert "0.5914" not in facts_part and "2026-11-15" not in facts_part and "abc" not in facts_part


def test_no_providers_means_template():
    assert build_advice_llm(FACTS, [])["source"] == "template"
