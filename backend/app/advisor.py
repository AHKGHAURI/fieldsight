"""Engine 5 (text): turn the facts dict into short advice in Urdu, Roman Urdu and English.

Hand-written templates: always available, no API key, and they only use numbers from the facts.
They are the fallback for (and the reference to check) any LLM wording added later.
The Urdu still needs review by a native speaker (build guide section 7, Test E).
"""
import re
from datetime import date

LANGS = ("ur", "roman_ur", "en")

MONTHS = {
    "ur": ["جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر"],
    "roman_ur": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                 "October", "November", "December"],
}
MONTHS["en"] = MONTHS["roman_ur"]

CROPS = {
    "ur": {"wheat": "گندم", "rice": "دھان", "cotton": "کپاس", "sugarcane": "گنا", "maize": "مکئی"},
    "roman_ur": {"wheat": "gandum", "rice": "dhaan", "cotton": "kapaas", "sugarcane": "ganna", "maize": "makai"},
    "en": {"wheat": "wheat", "rice": "rice", "cotton": "cotton", "sugarcane": "sugarcane", "maize": "maize"},
}

LOCATIONS = {
    "ur": {"north": "شمالی", "south": "جنوبی", "east": "مشرقی", "west": "مغربی",
           "north-east": "شمال مشرقی", "north-west": "شمال مغربی", "south-east": "جنوب مشرقی",
           "south-west": "جنوب مغربی", "centre": "درمیانی"},
    "roman_ur": {"north": "shumali", "south": "junoobi", "east": "mashriqi", "west": "maghribi",
                 "north-east": "shumal mashriqi", "north-west": "shumal maghribi", "south-east": "junoob mashriqi",
                 "south-west": "junoob maghribi", "centre": "darmiyani"},
    "en": {"north": "northern", "south": "southern", "east": "eastern", "west": "western",
           "north-east": "north-east", "north-west": "north-west", "south-east": "south-east",
           "south-west": "south-west", "centre": "central"},
}

HEADLINE = {
    "ur": {"green": "آپ کی فصل ٹھیک لگ رہی ہے۔", "yellow": "فصل پر توجہ دیں۔", "red": "فوری توجہ کی ضرورت ہے۔"},
    "roman_ur": {"green": "Aap ki fasal theek lag rahi hai.", "yellow": "Fasal par tawajjo dein.",
                 "red": "Fori tawajjo ki zaroorat hai."},
    "en": {"green": "Your crop looks healthy.", "yellow": "Your crop needs attention.",
           "red": "Your crop needs urgent attention."},
}

CONFIDENCE = {
    "ur": {"high": "یقین: زیادہ", "medium": "یقین: درمیانہ", "low": "یقین: کم"},
    "roman_ur": {"high": "Yaqeen: zyada", "medium": "Yaqeen: darmiyana", "low": "Yaqeen: kam"},
    "en": {"high": "Confidence: high", "medium": "Confidence: medium", "low": "Confidence: low"},
}

# One sentence per reason code. Placeholders are filled only from the reason's own parameters.
SENTENCES = {
    "ur": {
        "irrigate_now": "آج پانی لگائیں، تقریباً {depth_mm} ملی میٹر۔",
        "irrigate_soon": "{when} پانی لگائیں ({date_txt} تک)، تقریباً {depth_mm} ملی میٹر۔",
        "irrigate_later": "اگلا پانی تقریباً {date_txt} کو، یعنی {days} دن بعد۔",
        "no_irrigation_this_week": "اس ہفتے پانی کی ضرورت نہیں۔",
        "rain_expected": "اگلے دو دن میں تقریباً {rain_mm} ملی میٹر بارش متوقع ہے، اس لیے پانی لگانے سے پہلے انتظار کریں۔",
        "vigour_falling": "پچھلی تصویر کے مقابلے میں فصل کی صحت کم ہوئی ہے۔ کھیت جا کر پتے دیکھیں۔",
        "weak_zone": "کھیت کا {location_txt} حصہ کمزور لگ رہا ہے (تقریباً {share} فیصد)۔ وہاں جا کر دیکھیں۔",
        "weak_zone_scattered": "کھیت میں جگہ جگہ کمزور حصے ہیں (تقریباً {share} فیصد)۔ کھیت کا چکر لگا کر دیکھیں۔",
        "stale_image": "سیٹلائٹ کی آخری صاف تصویر {days} دن پرانی ہے، اس لیے یہ اندازہ کم یقینی ہے۔",
        "no_clear_image": "بادل یا دھند کی وجہ سے کوئی صاف سیٹلائٹ تصویر نہیں ملی۔",
        "ask_last_irrigation": "پانی کا درست وقت بتانے کے لیے بتائیں کہ آخری بار پانی کب لگایا تھا۔",
        "tell_last_irrigation": "آخری بار پانی لگانے کے بعد 'میں نے پانی لگایا' دبائیں تاکہ مشورہ درست ہو۔",
        "need_crop_info": "پانی کا مشورہ لینے کے لیے فصل اور بوائی کی تاریخ بتائیں۔",
        "healthy": "اگلی جانچ چند دن بعد۔",
    },
    "roman_ur": {
        "irrigate_now": "Aaj pani lagayein, taqreeban {depth_mm} millimeter.",
        "irrigate_soon": "{when} pani lagayein ({date_txt} tak), taqreeban {depth_mm} millimeter.",
        "irrigate_later": "Agla pani taqreeban {date_txt} ko, yaani {days} din baad.",
        "no_irrigation_this_week": "Is haftay pani ki zaroorat nahin.",
        "rain_expected": "Aglay do din mein taqreeban {rain_mm} millimeter barish mutawaqqe hai, "
                         "is liye pani lagane se pehle intezar karein.",
        "vigour_falling": "Pichli tasveer ke muqablay mein fasal ki sehat kam hui hai. Khet ja kar pattay dekhein.",
        "weak_zone": "Khet ka {location_txt} hissa kamzor lag raha hai (taqreeban {share} feesad). Wahan ja kar dekhein.",
        "weak_zone_scattered": "Khet mein jagah jagah kamzor hissay hain (taqreeban {share} feesad). "
                               "Khet ka chakkar laga kar dekhein.",
        "stale_image": "Satellite ki aakhri saaf tasveer {days} din purani hai, is liye yeh andaza kam yaqeeni hai.",
        "no_clear_image": "Badal ya dhund ki wajah se koi saaf satellite tasveer nahin mili.",
        "ask_last_irrigation": "Pani ka durust waqt batane ke liye batayein ke aakhri baar pani kab lagaya tha.",
        "tell_last_irrigation": "Aakhri baar pani lagane ke baad 'Main ne pani lagaya' dabayein taake mashwara durust ho.",
        "need_crop_info": "Pani ka mashwara lene ke liye fasal aur buwai ki tareekh batayein.",
        "healthy": "Agli jaanch chand din baad.",
    },
    "en": {
        "irrigate_now": "Irrigate today, about {depth_mm} mm.",
        "irrigate_soon": "Irrigate {when} (by {date_txt}), about {depth_mm} mm.",
        "irrigate_later": "Next irrigation around {date_txt}, in {days} days.",
        "no_irrigation_this_week": "No irrigation needed this week.",
        "rain_expected": "About {rain_mm} mm of rain is expected in the next two days, so wait before irrigating.",
        "vigour_falling": "Crop health has dropped since the previous image. Walk the field and check the leaves.",
        "weak_zone": "The {location_txt} part of the field looks weaker (about {share}%). Go and check it.",
        "weak_zone_scattered": "There are weaker patches across the field (about {share}%). Walk around the field.",
        "stale_image": "The last clear satellite image is {days} days old, so this estimate is less certain.",
        "no_clear_image": "No clear satellite image was found because of cloud or fog.",
        "ask_last_irrigation": "Tell us when you last irrigated so we can give the right watering date.",
        "tell_last_irrigation": "After you irrigate, press 'I irrigated' so the advice stays accurate.",
        "need_crop_info": "Tell us the crop and sowing date to get irrigation advice.",
        "healthy": "Next check in a few days.",
    },
}

WHEN = {
    "ur": {0: "آج", 1: "کل", "n": "{n} دن کے اندر"},
    "roman_ur": {0: "Aaj", 1: "Kal", "n": "{n} din ke andar"},
    "en": {0: "today", 1: "tomorrow", "n": "within {n} days"},
}
INTRO = {
    "ur": "{crop}، بوائی کو {das} دن۔",
    "roman_ur": "{crop}, buwai ko {das} din.",
    "en": "{crop}, {das} days after sowing.",
}


def _date_txt(iso: str, lang: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[lang][d.month - 1]}"


def _when(days: int, lang: str) -> str:
    w = WHEN[lang]
    return w[days] if days in (0, 1) else w["n"].format(n=days)


def _sentence(reason: dict, lang: str) -> str:
    code, s = reason["code"], SENTENCES[lang]
    if code in ("irrigate_now", "irrigate_soon") and reason.get("depth_mm") is None:
        return ""
    if code == "irrigate_now":
        return s[code].format(depth_mm=reason["depth_mm"])
    if code == "irrigate_soon":
        return s[code].format(when=_when(reason["days"], lang), date_txt=_date_txt(reason["date"], lang),
                              depth_mm=reason["depth_mm"])
    if code == "irrigate_later":
        return s[code].format(date_txt=_date_txt(reason["date"], lang), days=reason["days"])
    if code == "rain_expected":
        return s[code].format(rain_mm=f"{reason['rain_mm']:g}")
    if code == "weak_zone":
        share = round(reason["share_pct"])
        if reason["location"] == "scattered":
            return s["weak_zone_scattered"].format(share=share)
        return s[code].format(location_txt=LOCATIONS[lang][reason["location"]], share=share)
    if code == "stale_image":
        return s[code].format(days=reason["days"])
    return s[code]


def build_advice(facts: dict, lang: str) -> dict:
    """Template advice for one language: {headline, lines, confidence, text}."""
    lines = []
    if facts.get("crop") and facts.get("days_after_sowing") is not None:
        crop = CROPS[lang][facts["crop"]]
        lines.append(INTRO[lang].format(crop=crop if lang == "ur" else crop.capitalize(),  # starts a sentence
                                        das=facts["days_after_sowing"]))
    # When waiting for rain, don't also say "irrigate soon": the rain line replaces it
    skip = {"irrigate_soon", "irrigate_now"} if facts.get("action") == "wait_for_rain" else set()
    for r in facts["reasons"]:
        if r["code"] in skip:
            continue
        text = _sentence(r, lang)
        if text:
            lines.append(text)
    headline = HEADLINE[lang][facts["status"]]
    confidence = CONFIDENCE[lang][facts["confidence"]]
    return {"headline": headline, "lines": lines, "confidence": confidence,
            "text": " ".join([headline, *lines, confidence + ("۔" if lang == "ur" else ".")])}


def build_all(facts: dict) -> dict:
    return {lang: build_advice(facts, lang) for lang in LANGS} | {"source": "template"}


# ---- guard for LLM wording -----------------------------------------------------------------------
_EASTERN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_NUM = re.compile(r"\d+(?:\.\d+)?")


def numbers_in(text: str) -> set[str]:
    """Numbers in a text, with Urdu/Arabic digits converted and trailing .0 removed."""
    found = _NUM.findall(text.translate(_EASTERN_DIGITS))
    return {f"{float(n):g}" for n in found}


def allowed_numbers(facts: dict) -> set[str]:
    """Every number the advice may contain: reason parameters, days after sowing, day-of-month of dates."""
    allowed = set()
    for r in facts["reasons"]:
        for k, v in r.items():
            if isinstance(v, bool):
                continue
            if isinstance(v, (int, float)):
                allowed |= {f"{float(v):g}", f"{float(round(v)):g}"}
            if k == "date":
                allowed.add(str(date.fromisoformat(v).day))
    if facts.get("days_after_sowing") is not None:
        allowed.add(f"{float(facts['days_after_sowing']):g}")
    return allowed
