# Fasal Nigehbaan — Satellite Crop Health & Irrigation Advisor

> "We watch your field from space every few days and tell you, in Urdu, whether your crop is healthy and when it needs water."

Capital Youth Expo — Innovation Sprint (04-HK), **Track 4: Smart Agriculture & Climate**.
Build window Nov 16–28, 2026 · Finale Dec 2, 2026.

## What it does
1. The farmer draws their field on a satellite map, picks the crop and sowing date.
2. The backend reads free **Sentinel-2** images and computes a crop-health (**NDVI**) time series and a within-field weak/strong zone map.
3. A transparent **FAO-56 water-balance model** (crop coefficient × evapotranspiration − rain) using **Open-Meteo** weather estimates when to irrigate.
4. Simple rules turn this into a **Green / Yellow / Red** status with reasons and a confidence level.
5. An LLM only *phrases* the computed facts in simple **Urdu / Roman Urdu** (template fallback if it fails), and text-to-speech reads it aloud.
6. "I irrigated" resets the water balance so advice stays accurate.

This is a **decision-support advisory**, not an automatic irrigation controller. NDVI shows crop vigour, not soil moisture.

## Status
Under construction. See [PROGRESS.md](PROGRESS.md) for the current state and next steps.

## Repository layout
```
backend/    Python FastAPI service (satellite, weather, water balance, rules, advisory, TTS, cache)
frontend/   React + Vite + Leaflet web app
docs/       Design notes, validation results, pitch material
```

## Branching workflow
See [CONTRIBUTING.md](CONTRIBUTING.md). Short version: never commit straight to `main`; work on a `feature/*` branch, open a pull request into `develop`; `develop` is merged into `main` only for tested, demo-ready releases.

## Setup
Requirements: Python 3.12+ and Node.js 20+.
1. Backend: see [backend/README.md](backend/README.md). Run with `uvicorn app.main:app --reload --port 8000`.
2. Frontend: see [frontend/README.md](frontend/README.md). Run with `npm install && npm run dev`, then open http://localhost:5173.
3. Optional: copy `.env.example` to `.env` and fill in API keys. Never commit `.env`.

## Credits and external services
The hackathon rules require every external API, dataset and library to be disclosed.

| Item | Use | Licence / terms |
|---|---|---|
| Sentinel-2 L2A imagery (Copernicus / ESA) | Satellite images for NDVI | Copernicus open data licence |
| Earth Search STAC (Element 84, AWS Open Data) | Searching and reading Sentinel-2 Collection 1 | Free, no account |
| Open-Meteo forecast API | Weather, rain, FAO reference ET0 | CC BY 4.0, non-commercial free tier |
| FAO Irrigation and Drainage Paper 56 | Crop coefficients (Kc) and water-balance method | Cited reference |
| pystac-client, rasterio, numpy, shapely, pyproj, httpx, Pillow | Backend geospatial processing | Open source |
| FastAPI, Uvicorn, python-dotenv, pytest | Backend API and tests | Open source |
| React, Vite, Leaflet, react-leaflet | Frontend and map | Open source |
| Leaflet-Geoman (free edition) | Drawing the field polygon | MIT |
| Esri World Imagery basemap | Satellite background map | Esri terms of use; attribution shown on the map |
| Google Gemini API (`gemini-3.5-flash`) | Rewording computed advice in simple Urdu / Roman Urdu / English (never decides) | Google API terms; free tier |
| Groq API (`openai/gpt-oss-120b`) | Backup for the wording step | Groq terms; free tier |
| Recharts | Crop-health and soil-water charts | MIT |
| Noto Nastaliq Urdu (Google Fonts) | Readable Urdu script | SIL Open Font License |
| Google Gemini text-to-speech (`gemini-3.8-flash-tts`, voice "Kore") | Reading the advice aloud in Urdu / English | Google API terms; free tier |
| Groq Whisper (`whisper-large-v3`) | Development check only: transcribing generated audio to confirm it is intelligible (not used by the app) | Groq terms |
| Browser Web Speech API | Fallback voice if server audio fails | Built into browsers |
