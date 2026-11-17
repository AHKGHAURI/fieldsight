# Backend (FastAPI)

Python service for satellite NDVI, weather, water balance, rules, advisory, TTS and cache.

## Setup
Requires Python 3.12+ (tested on 3.13).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```
Optional: copy `../.env.example` to `../.env` and add API keys. Everything works without them, using fallbacks.

## Run
```bash
uvicorn app.main:app --reload --port 8000
```
- http://localhost:8000/api/health reports the status of the satellite, weather, LLM and TTS providers.
- http://localhost:8000/docs shows interactive API docs.

## API
### `POST /api/analyze`
```json
{"polygon": {"type": "Polygon", "coordinates": [[[73.199, 31.299], [73.201, 31.299], [73.201, 31.3008], [73.199, 31.3008], [73.199, 31.299]]]},
 "crop": "wheat", "sowing_date": "2026-11-10", "soil": "loam", "days_back": 120}
```
Coordinates are **[longitude, latitude]**. If they look swapped, the request is rejected.
Optional: `"irrigations": [{"date": "2026-11-06", "depth_mm": 50}]`. Omit `depth_mm` to mean the field was fully refilled (the "I irrigated" button).

The response also has:
- `weather`: 14 past days and a 7-day forecast (ET0, rain, temperature), plus `next_3d` totals
- `water_balance`: needs `crop` and `sowing_date`. Contains:
  - `days_after_sowing`, `stage`, `kc_today`
  - bucket size: `taw_mm`, `raw_mm`
  - `depletion_now_mm`, `irrigate_now`, `irrigate_by`, `days_until_irrigation`, `suggested_depth_mm` (net depth to refill)
  - `daily` rows
- `notes`: honest caveats, e.g. when the start of the balance had to be assumed
- `errors`: if one engine fails, the other's result is still returned

- `zones`: from the latest clear image:
  - `zone_shares_pct`: weaker / normal / stronger, split at the 20th and 80th percentiles; used to colour the map
  - `weak_zone`: pixels more than 0.1 below the field median, with `share_pct`, `gap_vs_rest` and `location` (e.g. `north-west`, `centre`, `scattered`)
  - `overlay`: image URLs and `bounds` [W, S, E, N] for Leaflet's ImageOverlay

- `status` (green / yellow / red), `confidence` (high / medium / low), `facts` and `advice`:
  - `facts`: the build guide's facts JSON (section 5.5). Every number the advice may use lives here. `reasons` are codes plus their numbers, e.g. `{"code": "irrigate_soon", "days": 2, "date": "2026-11-22", "depth_mm": 50}`.
  - `advice.ur`, `advice.roman_ur`, `advice.en`: each has `headline`, `confidence`, the full `text` and its `source` (`gemini`, `groq` or `template`). `advice.template` keeps the template wording, and `advice.rejected` lists any LLM text that failed the checks.

**LLM wording (`app/llm.py`).** Gemini, then Groq, rephrase the facts. The model only sees crop, days after sowing, the alert in words (never colours), the confidence and the reason list. Each language is checked:
- no number that isn't in the facts (Urdu digits are converted first)
- 15–110 words
- the right script

Any language that fails falls back to the next provider, then to the template. Set `ADVICE_USE_LLM=false` in `.env` to always use the templates. A fresh analysis takes about 10 s extra with the LLM; same-day repeats are cached.

Rules (`app/rules.py`, thresholds at the top of the file):

| Rule | Fires when | Effect |
|---|---|---|
| R1 | Depletion reaches RAW within 3 days, or already has | Yellow / red, irrigate soon / now |
| R2 | NDVI fell more than 0.08 between the last two clear scenes at least 5 days apart, and the crop is not late-season | Reason; raises status one level if R1 also fired |
| R3 | The weak area is over 25% of the field and at least 0.1 below the rest | Reason with location; advise a field walk |
| R4 | 10 mm or more of rain expected today or tomorrow while irrigation is due | "Wait for rain", yellow |
| R5 | The last clear image is over 10 days old | Confidence low |
| R6 | Nothing fired | Green, healthy |

Confidence also drops to medium when the image is over 5 days old, the field has fewer than 50 clear pixels, or no sowing date is given. It drops to low when the irrigation history is unknown or weather is missing.

### `POST /api/tts`
Request: `{"text": "...", "lang": "ur" | "en"}`. Returns the spoken text as WAV audio from Gemini text-to-speech (`gemini-3.8-flash-tts`, with the lite model as fallback; voice `Kore`).
- Audio is cached on disk per text, so the same advice is only synthesised once. A first request takes about 10–12 s for 25 s of speech; a repeat takes about 0.4 s.
- Returns 503 if no Gemini key is set, so the app can fall back to the browser voice.
- Only the advice text is sent to the voice model, with no instruction: an English style instruction was being read aloud. Checked by transcribing the audio back with Whisper in auto-detect mode (forcing Urdu hid that English).

### `GET /api/ndvi-image?field_id=…&date=YYYY-MM-DD&mode=ndvi|zones`
Returns a transparent PNG of the field on that date. It's reprojected to latitude/longitude so it lines up on the map, and the bounds are also sent in the `X-Bounds` header. It only works for fields and dates that have already been analysed (it reads from the scene cache), so it can also drive the season replay slider.

Crop coefficients, root depths, soil water capacity and p live in `app/data/crops.json`. They are approximate FAO-56 values, editable, and still to be reviewed by an agronomist.
Returns `field` (area), and `ndvi` with:
- `series`: one entry per satellite date, with `status` `ok` / `haze` / `cloudy` and a `smoothed` value (3-point median of ok scenes)
- `summary`: latest clear value, `data_age_days`, `trend_per_10d`
- `latest_scene`
- `timing`

Weather, water balance and advice are added in later milestones.

**Speed (measured from Pakistan, 25 scenes / 120 days):**
- First analysis of a new field: about 60 s. Every scene is read once from AWS us-west-2, and the time is dominated by network latency.
- Same field later the same day: about 0.5 s (cached scenes and search results).
- Same request repeated the same day: about 0.2 s.

### Caches (`backend/cache/`, git-ignored)
| Cache | Contents | Valid for |
|---|---|---|
| `scenes/<field>/<scene>.npz` | Per-scene NDVI window and stats | Forever (past images never change) |
| `search/` | Catalogue search results | 6 h (`S2_SEARCH_CACHE_TTL_S`) |
| `daily/` | Full response | That day; not saved if any scene failed |

## Test
```bash
pytest -q
```
Unit tests use fakes for external services, so they run offline.

## Structure
```
app/main.py        FastAPI app, CORS, routes
app/config.py      settings from environment / .env
app/health.py      provider health checks
app/schemas.py     request models
app/geo.py         polygon validation (incl. swapped lat/lon), geodesic area, field id
app/satellite.py   Engine 1: STAC search, windowed COG reads, cloud mask, NDVI, parallel + cached
app/timeseries.py  haze flagging, smoothing, summary (pure functions)
app/cache.py       scene / search / weather / daily file caches
app/weather.py     Open-Meteo daily ET0, rain, temperature (cached 1 h)
app/waterbalance.py Engine 3: Kc x ET0 soil bucket, irrigate-by date (pure functions)
app/water.py       glue: weather window + balance start date + caveat notes
app/data/crops.json editable crop / soil assumptions
app/zones.py       Engine 2: percentile zone map, weak area, compass location (pure numpy)
app/overlay.py     reproject UTM -> lat/lon, NDVI colour scale / zone colours -> PNG
app/rules.py       Engine 4: rules R1-R6 + confidence -> facts (pure functions)
app/advisor.py     Engine 5 (text): Urdu / Roman Urdu / English templates from facts + number guard
app/llm.py         Gemini -> Groq rewording with checks and template fallback
app/tts.py         Engine 5 (voice): Gemini text-to-speech -> WAV, cached, model fallback
tests/          pytest tests
```
