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

## Test
```bash
pytest -q
```
Unit tests use fakes for external services, so they run offline.

## Structure
```
app/main.py     FastAPI app, CORS, routes
app/config.py   settings from environment / .env
app/health.py   provider health checks
tests/          pytest tests
```
