"""Engine 5 (LLM wording): Gemini (then Groq) rephrases the computed facts in simple language.

The LLM never decides anything: it only rewords facts already computed by the rules. Every language
is checked (numbers must come from the facts, sensible length, right script); anything that fails
falls back to the next provider and finally to the hand-written template.
"""
import json
import logging
import re

import httpx

from . import config
from .advisor import LANGS, allowed_numbers, build_all, numbers_in

log = logging.getLogger(__name__)

MIN_WORDS, MAX_WORDS = 15, 110
_URDU = re.compile(r"[؀-ۿ]")

# English words seen (or likely) in LLM Urdu: the app's Urdu must be plain Urdu. ملی میٹر and سیٹلائٹ are
# standard in Urdu and used by the templates, so they are allowed.
ENGLISH_IN_URDU = ["پیچز", "پیچ", "چیک", "ہیلتھ", "کراپ", "فیلڈ", "ایریا", "پرسنٹ", "کنفیڈنس", "واٹر", "ڈیٹا",
                   "اریگیشن", "ایریگیشن", "اسٹیٹس", "سٹیٹس", "ایڈوائس", "زون"]
ENGLISH_IN_ROMAN = ["check", "crop", "health", "patch", "patches", "field", "area", "confidence", "percent",
                    "water", "irrigation", "irrigate", "status", "advice", "zone", "weak", "data"]
_ROMAN_ENGLISH = re.compile(r"\b(" + "|".join(ENGLISH_IN_ROMAN) + r")\b", re.I)

PROMPT = """You write short irrigation and crop-health advice for small farmers in Pakistan.
Rewrite the advice below in simple, friendly, spoken language that a farmer understands when it is read aloud.

Strict rules:
- Use ONLY the information in FACTS. Do not add any number, date, quantity, product, fertiliser, pesticide or
  disease that is not in FACTS.
- Keep every number exactly as in FACTS. Write dates as day + month name (for example "22 November").
- Do not use the word NDVI or technical terms. Say "crop health" instead. Do not mention any colour.
- A "location" of "scattered" means weak patches spread across the field.
- Start with what to do. Mention the confidence level at the end.
- 40 to 70 words per language.
- "ur": Urdu script. "roman_ur": Roman Urdu (Urdu in Latin letters). "en": simple English.
- In "ur" and "roman_ur" use only plain Urdu words that a village farmer uses. Never use English words, not even
  written in Urdu script (for example do not write پیچز, چیک, ہیلتھ, کراپ, فیلڈ; write حصے, دیکھیں, صحت, فصل, کھیت).
  Write month names in Urdu script (نومبر).

Return only JSON: {{"ur": "...", "roman_ur": "...", "en": "..."}}

FACTS:
{facts}

REFERENCE WORDING (correct but plain; keep its meaning):
{reference}
"""


ALERT_WORDS = {"green": "crop looks healthy", "yellow": "needs attention", "red": "needs urgent attention"}


def llm_facts(facts: dict) -> dict:
    """Only what the advice should say. Status colours become words (models read "yellow" as the crop's
    colour), and technical values such as raw NDVI or image dates are left out."""
    return {
        "crop": facts.get("crop"),
        "days_after_sowing": facts.get("days_after_sowing"),
        "alert": ALERT_WORDS[facts["status"]],
        "confidence": facts["confidence"],
        "points_to_say": facts["reasons"],
    }


def _prompt(facts: dict, templates: dict) -> str:
    reference = json.dumps({lang: templates[lang]["text"] for lang in LANGS}, ensure_ascii=False, indent=1)
    return PROMPT.format(facts=json.dumps(llm_facts(facts), ensure_ascii=False, indent=1), reference=reference)


def check_text(text: str, lang: str, allowed: set[str]) -> str | None:
    """Return a problem description, or None if the text is acceptable."""
    if not isinstance(text, str) or not text.strip():
        return "empty"
    words = len(text.split())
    if not MIN_WORDS <= words <= MAX_WORDS:
        return f"{words} words"
    extra = numbers_in(text) - allowed
    if extra:
        return f"numbers not in facts: {sorted(extra)}"
    urdu_chars = len(_URDU.findall(text))
    if lang == "ur" and urdu_chars < len(text) * 0.4:
        return "not Urdu script"
    if lang == "ur" and re.search(r"[A-Za-z]", text):  # e.g. "20 November" or "NDVI" inside Urdu text
        return "Latin letters in Urdu text"
    if lang == "ur":
        found = [w for w in ENGLISH_IN_URDU if re.search(rf"(?<![؀-ۿ]){w}(?![؀-ۿ])", text)]
        if found:
            return f"English words in Urdu: {found}"
    if lang == "roman_ur":
        m = _ROMAN_ENGLISH.search(text)
        if m:
            return f"English word in Roman Urdu: {m.group(0)}"
    if lang != "ur" and urdu_chars:
        return "contains Urdu script"
    return None


def _call_gemini(prompt: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json",
                                 # rewording needs little reasoning; measured 5.0 s -> 2.5 s
                                 "thinkingConfig": {"thinkingLevel": "low"}}}
    r = httpx.post(url, json=body, headers={"x-goog-api-key": config.GEMINI_API_KEY}, timeout=config.LLM_TIMEOUT_S)
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return json.loads("".join(p.get("text", "") for p in parts))


def _call_groq(prompt: str) -> dict:
    body = {"model": config.GROQ_MODEL, "temperature": 0.3, "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}]}
    r = httpx.post("https://api.groq.com/openai/v1/chat/completions", json=body,
                   headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"}, timeout=config.LLM_TIMEOUT_S)
    r.raise_for_status()
    return json.loads(r.json()["choices"][0]["message"]["content"])


def providers() -> list[tuple[str, callable]]:
    out = []
    if not config.ADVICE_USE_LLM:
        return out
    if config.GEMINI_API_KEY:
        out.append(("gemini", _call_gemini))
    if config.GROQ_API_KEY:
        out.append(("groq", _call_groq))
    return out


def build_advice_llm(facts: dict, call_providers: list | None = None) -> dict:
    """Advice per language from the first provider whose text passes the checks; template otherwise."""
    templates = build_all(facts)
    allowed = allowed_numbers(facts)
    prompt = _prompt(facts, templates)
    result = {lang: dict(templates[lang], source="template") for lang in LANGS}
    pending = set(LANGS)
    rejected = []

    for name, call in (call_providers if call_providers is not None else providers()):
        if not pending:
            break
        try:
            out = call(prompt)
        except Exception as exc:  # network, quota, bad JSON: try the next provider
            log.warning("LLM %s failed: %s", name, exc)
            rejected.append({"provider": name, "lang": "*", "problem": type(exc).__name__})
            continue
        for lang in sorted(pending):
            text = (out or {}).get(lang)
            problem = check_text(text, lang, allowed)
            if problem:
                rejected.append({"provider": name, "lang": lang, "problem": problem})
                continue
            result[lang] = {"text": text.strip(), "source": name,
                            "headline": templates[lang]["headline"], "confidence": templates[lang]["confidence"]}
            pending.discard(lang)

    result["template"] = {lang: templates[lang]["text"] for lang in LANGS}
    result["rejected"] = rejected
    sources = {result[lang]["source"] for lang in LANGS}
    result["source"] = sources.pop() if len(sources) == 1 else "mixed"
    return result
