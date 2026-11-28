"""Central settings, read from environment variables (and backend/.env or project-root .env if present)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")
load_dotenv(BACKEND_DIR.parent / ".env")

# Vercel sets VERCEL=1. There the code folder is read-only and only /tmp is writable (not kept between
# instances), and nothing runs between requests: so caches and the database go to /tmp and the background
# warm-up / cleanup are off by default. The sample fields' satellite data ships in app/data/seed instead.
ON_VERCEL = bool(os.getenv("VERCEL"))
_WRITABLE = Path("/tmp/fieldsight") if ON_VERCEL else BACKEND_DIR
_BG_DEFAULT = "false" if ON_VERCEL else "true"

# Data sources (no account needed)
STAC_URL = os.getenv("STAC_URL", "https://earth-search.aws.element84.com/v1")
# Collection 1: consistent reprocessing with correct offset metadata (see PROGRESS.md, Test B)
S2_COLLECTION = os.getenv("S2_COLLECTION", "sentinel-2-c1-l2a")
OPEN_METEO_URL = os.getenv("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")
# Historical-forecast API: for replays (as_of_date in the past) and sowings older than 92 days.
# It stores the forecast as it was issued on each date, so a replay shows what a farmer would have seen.
OPEN_METEO_HISTORICAL_URL = os.getenv(
    "OPEN_METEO_HISTORICAL_URL", "https://historical-forecast-api.open-meteo.com/v1/forecast")

# Optional keys: the app degrades gracefully without them
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()  # pasted keys often carry a trailing newline/space
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()  # pasted keys often carry a trailing newline/space
# Model names checked against each provider's model list on 2026-11-16; override in .env if they change
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "25"))
# Text-to-speech (Gemini). Chosen 2026-11-16: Whisper transcript of the full model matched the Urdu text;
# the lite model misheard a word, so it is only the fallback.
TTS_MODELS = [m.strip() for m in os.getenv("TTS_MODELS", "gemini-3.8-flash-tts,gemini-3.8-flash-lite-tts").split(",")]
TTS_VOICE = os.getenv("TTS_VOICE", "Kore")
TTS_MAX_CHARS = int(os.getenv("TTS_MAX_CHARS", "1200"))
TTS_TIMEOUT_S = float(os.getenv("TTS_TIMEOUT_S", "60"))
# Set to "false" to always use the hand-written templates (e.g. if the Urdu reviewer prefers them)
ADVICE_USE_LLM = os.getenv("ADVICE_USE_LLM", "true").strip().lower() in ("1", "true", "yes")

# Abuse / cost protection. Limits are "requests/seconds" per client (0/... = no limit).
def _rate(name: str, default: str) -> tuple[int, float]:
    n, _, s = os.getenv(name, default).partition("/")
    return int(n), float(s or 60)


RATE_LIMITS = {
    "tts": _rate("RATE_LIMIT_TTS", "12/60"),          # voice: paid Gemini calls
    "advice": _rate("RATE_LIMIT_ADVICE", "20/60"),    # AI wording: paid LLM calls
    "analyze": _rate("RATE_LIMIT_ANALYZE", "20/60"),  # satellite + weather work
    "auth": _rate("RATE_LIMIT_AUTH", "10/60"),        # sign up / log in / reset: slows password guessing
}
# Behind a reverse proxy, read the client address from X-Forwarded-For (only enable when a proxy sets it)
TRUST_PROXY = os.getenv("TRUST_PROXY", "false").strip().lower() in ("1", "true", "yes")
# How many proxies in front of the server append to X-Forwarded-For (client address = that many from the right)
TRUSTED_PROXY_HOPS = max(1, int(os.getenv("TRUSTED_PROXY_HOPS", "1")))
# The voice endpoint only speaks advice text signed by this server (see signing.py). Key: any long
# random string; if empty, one is generated and kept in CACHE_DIR/signing.key.
ADVICE_SIGNING_KEY = os.getenv("ADVICE_SIGNING_KEY", "").strip()  # pasted keys often carry a trailing newline/space
TTS_REQUIRE_SIGNATURE = os.getenv("TTS_REQUIRE_SIGNATURE", "true").strip().lower() in ("1", "true", "yes")

# Frontend origins allowed to call the API (comma-separated)
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
# Optional pattern for sites with changing addresses, e.g. every Vercel deployment of the website:
#   CORS_ORIGIN_REGEX=https://(fasal-nigehbaan|fieldsight)(-[a-z0-9-]+)?\.vercel\.app
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX", "").strip() or None

CACHE_DIR = Path(os.getenv("CACHE_DIR", _WRITABLE / "cache"))
# Built frontend (npm run build). If this folder exists, the API also serves the app from "/" (one
# container, same address, no CORS needed). In development the Vite server serves it instead.
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", BACKEND_DIR.parent / "frontend" / "dist"))
# Delete old cache entries at start-up and then daily (see cache.prune); "false" to manage it yourself
CACHE_PRUNE = os.getenv("CACHE_PRUNE", _BG_DEFAULT).strip().lower() in ("1", "true", "yes")
# Season Replay / water saved: what one hour of tubewell pumping delivers. 1 cusec (28.3 L/s) = 102 m3/h,
# a common size in Punjab. Only used to translate saved water into pumping hours (stated in the app).
PUMP_M3_PER_HOUR = float(os.getenv("PUMP_M3_PER_HOUR", "102"))
# Analyse the sample fields at start-up and every few hours so "Try a sample field" is instant
WARM_SAMPLES = os.getenv("WARM_SAMPLES", _BG_DEFAULT).strip().lower() in ("1", "true", "yes")
# Copy the shipped sample-field satellite data (app/data/seed) into the cache at start-up
SEED_CACHE = os.getenv("SEED_CACHE", "true").strip().lower() in ("1", "true", "yes")
# Accounts and saved fields (SQLite). Not a cache: back this file up; never delete it to "clear cache".
# On Vercel /tmp is not kept: accounts there last only as long as one server instance (demo only).
DB_PATH = Path(os.getenv("DB_PATH", _WRITABLE / "storage" / "fasal.sqlite3"))
HTTP_TIMEOUT_S = float(os.getenv("HTTP_TIMEOUT_S", "10"))
HEALTH_CACHE_S = float(os.getenv("HEALTH_CACHE_S", "60"))  # reuse /api/health answers this long

# Satellite engine tuning (see build guide sections 4.2 and 5.1)
S2_MAX_CLOUD = float(os.getenv("S2_MAX_CLOUD", "60"))           # scene-level cloud % pre-filter
S2_MIN_CLEAR_FRACTION = float(os.getenv("S2_MIN_CLEAR_FRACTION", "0.3"))  # share of field pixels clear
S2_READ_THREADS = int(os.getenv("S2_READ_THREADS", "12"))  # 16 caused occasional read failures
S2_SEARCH_CACHE_TTL_S = float(os.getenv("S2_SEARCH_CACHE_TTL_S", str(6 * 3600)))
S2_DEFAULT_DAYS_BACK = int(os.getenv("S2_DEFAULT_DAYS_BACK", "120"))
WEATHER_CACHE_TTL_S = float(os.getenv("WEATHER_CACHE_TTL_S", "3600"))
# Windows entirely in the past (Season Replay of a past season): observed weather, safe to keep for weeks
WEATHER_PAST_TTL_S = float(os.getenv("WEATHER_PAST_TTL_S", str(30 * 24 * 3600)))
WEATHER_PAST_DAYS_MAX = 92   # Open-Meteo forecast API limit for past_days
WEATHER_FORECAST_DAYS = 7
# The water balance may look back further than the forecast API (Season Replay)
WATER_BALANCE_MAX_DAYS = int(os.getenv("WATER_BALANCE_MAX_DAYS", "400"))
# Each analysis reads many satellite scenes in parallel: run at most this many at once; the rest wait
# up to ANALYSIS_QUEUE_TIMEOUT_S seconds for a turn, then get 503 "busy" (cached answers never wait)
MAX_CONCURRENT_ANALYSES = int(os.getenv("MAX_CONCURRENT_ANALYSES", "3"))
ANALYSIS_QUEUE_TIMEOUT_S = float(os.getenv("ANALYSIS_QUEUE_TIMEOUT_S", "90"))
MAX_FIELD_HECTARES = float(os.getenv("MAX_FIELD_HECTARES", "400"))  # ~1000 acres; protects the server