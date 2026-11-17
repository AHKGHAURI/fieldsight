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
app/cache.py       scene / search / daily file caches
tests/          pytest tests
```
