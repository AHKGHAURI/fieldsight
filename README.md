# FieldSight — Satellite Crop Health & Irrigation Advisor

**Live demo: https://fieldsight-sigma.vercel.app** (works on a phone; no install, no sign-up: continue as guest).

*Formerly "Fasal Nigehbaan". Repository: [github.com/AHKGHAURI/fieldsight](https://github.com/AHKGHAURI/fieldsight).*

> "We watch your field from space every few days and tell you, in Urdu, whether your crop is healthy and when it needs water."

Capital Youth Expo — Innovation Sprint (04-HK), **Track 4: Smart Agriculture & Climate**.
Build window Nov 16–28, 2026 · Finale Dec 2, 2026.

<p align="center"><img src="docs/images/dashboard-urdu.jpg" width="420" alt="Dashboard in Urdu: a sample sugarcane field near Faisalabad with its crop-health map, status 'your crop looks healthy' and 'no water needed this week'"></p>

## The problem
Most farmers in Punjab irrigate by habit or by their canal turn, not by what the crop needs. Too much water wastes
scarce canal and tubewell water (and diesel); too little at the wrong stage costs yield. Field advisors cannot visit
every field, and most advisory apps are in English or need typing.

## What it does
1. The farmer draws the field on a satellite map (or taps **Try a sample field**), picks crop, sowing date and, if
   known, the last irrigation date.
2. The backend reads free **Sentinel-2** images for that field, removes clouds and haze, and builds a crop-health
   (**NDVI**) history plus a map of weaker and stronger parts of the field.
3. A **FAO-56 soil-water balance** (crop water use from **Open-Meteo** weather, minus useful rain, plus the farmer's
   irrigations) estimates when the root zone runs short of water.
4. Simple, tested rules turn this into **Green / Yellow / Red**, with a confidence level and the reasons.
5. An AI model only **rephrases** these computed facts in simple **Urdu / Roman Urdu / English**. Every number it writes
   is checked against the facts; if anything does not match, hand-written templates are used. The advice is then
   **read aloud** in Urdu.
6. "I irrigated", a daily reminder and a day-by-day **field diary** keep the advice accurate over the season.
7. Each field's dashboard shows **water saved this season so far** (following the app vs the crop's usual habit):
   irrigations, m³, tubewell hours, and rupees if the farmer enters their own cost per pumping hour.
8. **Season Replay** runs a whole season again, day by day with the weather that actually happened, and compares
   the app's advice with watering on a fixed habit.

## Season Replay: proof, not a promise
A real wheat field near Faisalabad, last season (sown ~5 Dec 2025, harvested April 2026, both read from its
satellite crop-health curve), replayed with that season's weather:

| | Following the app | Watering every 21 days (typical habit) |
|---|---:|---:|
| Irrigations | **3** | 6 |
| Days the crop was short of water | **0** | 6 |
| Water lost below the roots | **36 mm** | 217 mm |

**3 fewer irrigations, about 1,450 m³ (225 mm) of water saved on a 1.6-acre field, and no water stress.** The habit
interval and the water per irrigation are sliders, so judges can test any schedule (e.g. every 14 days: no stress,
but 9 irrigations and 437 mm lost). Weekly crop-health warnings use only images available up to that week.
Limits: real weather stands in for forecasts (a best case), and the farmer is assumed to irrigate the day the app says.

<p align="center"><img src="docs/images/replay-summary.jpg" width="380" alt="Season Replay summary"> <img src="docs/images/replay-chart.jpg" width="380" alt="Season Replay soil-water chart: following the app vs a 21-day habit"></p>

This is **decision support**, not an irrigation controller. NDVI shows crop vigour, not soil moisture.

## Try it in one minute
1. Open https://fieldsight-sigma.vercel.app (or run it yourself, below).
2. Continue as guest, then tap **Try a sample field**. It opens in 1–3 seconds: the sample fields' satellite data
   ships with the app, so the demo never waits for satellite downloads. Drawing your own field also works.
3. Tap **Listen** to hear the advice, switch language in the menu, and scroll to the water chart and field diary.
4. Back on the start screen, tap **Sample: last season's wheat** to open its Season Replay, and move the sliders.

## How it works
```mermaid
flowchart LR
  A[Field drawn on map] --> B[Sentinel-2 scenes<br/>Earth Search STAC]
  B --> C[Cloud / haze cleaning<br/>NDVI history + zones]
  A --> D[Open-Meteo weather<br/>ET0, rain, forecast]
  D --> E[FAO-56 soil-water balance<br/>+ farmer's irrigations]
  C --> F[Rules R1–R6<br/>status, confidence, reasons]
  E --> F
  F --> G[Facts]
  G --> H[Templates]
  G --> I[Gemini / Groq wording<br/>numbers checked]
  H --> J[Urdu advice + voice]
  I --> J
```

**Why the advice can be trusted**
- Every number in the advice comes from the computed facts; AI wording that adds or changes a number is rejected.
- If the app does not know the irrigation history, it **asks** ("When did you last irrigate?") instead of guessing a
  watering date.
- Each result carries a confidence level (image age, field size, weather availability, known history).
- Urdu text and voice are checked to contain no English words.

## What we have verified
See [docs/validation.md](docs/validation.md) for details and for what is **not** yet validated.
- NDVI values match our independent feasibility test (e.g. 22 Aug: 0.6426 vs 0.643); a hazy scene is flagged automatically.
- Speed on the live demo (hosted in the US, next to the satellite data): a new field about 3.5 s, sample fields
  1–3 s, first voice play about 6 s. From a server in Pakistan a new field takes 40–60 s; the same field later
  the same day is under 1 s (cached).
- 185 automated backend tests (rules, water balance, Season Replay, zones, AI checks, voice, accounts), run offline in CI.

## Limits (honest)
- Sentinel-2 pixels are 10 m: fields under about 2 acres have few pixels, and many Punjab plots are about 1 acre.
  Zones leave out the outer 10 m ring (it mixes in roads and neighbours); if too few inner pixels remain, the app
  reports no zones instead of guessing. An outline drawn across two plots still shows the other plot as "weak".
- Crop factors and soil water capacity are textbook FAO-56 values, not yet calibrated locally; no farmer field trial yet.
- Canal turns (warabandi) are not modelled yet.
- The daily reminder fires while the app is open (or the next time it is opened); no server push yet.
- On the free live demo, accounts and saved fields are not kept between server restarts (guest mode, samples,
  analysis, voice and Season Replay all work). A self-hosted server (Docker, below) keeps them.

## Run it
Requirements: Python 3.12+ and Node.js 20+. API keys are optional (without them: template wording and browser voice).

**One container (app + API on port 8000):**
```bash
docker build -t fieldsight .
docker run -p 8000:8000 --env-file .env -v fieldsight-data:/app/backend/storage -v fieldsight-cache:/app/backend/cache fieldsight
```

**Development:**
1. Backend: see [backend/README.md](backend/README.md) — `uvicorn app.main:app --reload --port 8000`
2. Frontend: see [frontend/README.md](frontend/README.md) — `npm install && npm run dev`, then open http://localhost:5173
3. Optional: copy `.env.example` to `.env` and add keys. Never commit `.env`.

To serve the built app from the backend (http://localhost:8000), run `npm --prefix frontend run build` first.

## Repository layout
```
backend/    FastAPI service: satellite, weather, water balance, rules, advice, voice, accounts, cache (+ tests)
frontend/   React + Vite + Leaflet web app (Urdu / Roman Urdu / English, phone-first)
docs/       Validation notes, demo script, deployment guide, screenshots
scripts/    Windows helpers for running a public demo from a PC (fallback to the Vercel deployment)
.github/    CI: backend tests, frontend lint and build on every pull request
```

Deployment (both parts on Vercel's free plan, redeployed on every merge to `main`): see [docs/deploy.md](docs/deploy.md).

## Team workflow
See [CONTRIBUTING.md](CONTRIBUTING.md): work on `feature/*` branches, pull requests into `develop`; `main` holds
tested, demo-ready releases. Progress log: [PROGRESS.md](PROGRESS.md).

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
| Vercel (Hobby plan) | Hosting the live website and the Python backend | Vercel terms; free plan |

## Licence
No open-source licence is granted: © 2026 the FieldSight team, all rights reserved. The code is public so judges
and visitors can read it; please ask before reusing it.
