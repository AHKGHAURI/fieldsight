# Frontend (React + Vite + Leaflet)

Farmer-facing web app: draw a field, get crop health, irrigation timing and advice in Urdu, Roman Urdu or English.

## Run (development)
Requires Node.js 20+. Start the backend first (see `../backend/README.md`), then:

```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Requests to `/api/*` are proxied to the backend on port 8000 (`vite.config.js`).
**After switching git branches, restart `npm run dev`.** Vite can lose its proxy settings otherwise.

## Other commands
- `npm run lint` checks the code (oxlint).
- `npm run build` creates a production build in `dist/`. Set `VITE_API_BASE` to the deployed backend URL.

## Screens (build guide section 10.1)
| Screen | What it shows |
|---|---|
| Home | Satellite map; polygon tool or "use my location"; the field's area with a small-field warning; crop, sowing date (approximate is fine) and soil; "My fields" |
| Field dashboard | Status card (traffic light + icon, big "irrigate by", advice, image age, confidence, Listen, I irrigated); map layer switch (crop health / zones / off) with legend; crop-health chart; soil-water chart; 7-day weather |
| How it works (?) | Method, limits, data credits |

Top bar: language (اردو / Roman Urdu / English, with right-to-left layout for Urdu), big text (A+), server status dot.

## Behaviour notes
- **Fast first answer:** `/api/analyze` is called with `use_llm=false`, so template advice shows at once. The AI wording comes from `/api/advice` and replaces it ("Improving wording…").
- **My fields and I irrigated** are saved in this browser (localStorage), including each field's irrigation dates. They're sent with every analysis, so the water balance resets. Nothing is stored on the server.
- **Voice:** "Listen" plays Gemini text-to-speech audio from `/api/tts`. Roman Urdu plays the Urdu audio, since it's the same spoken language. Audio is cached on the server and in the page, so replays are instant. If the server voice fails, the browser's own voice is used; if that has no Urdu either, the app says so.
- **Speed:** a field's first analysis takes 1–2 minutes from Pakistan, because satellite files are read from AWS in the US. Repeats are instant.

## Structure
```
src/App.jsx                  views (home / dashboard / about), analysis flow, settings
src/components/FieldMap.jsx  Leaflet map, Esri imagery, Geoman drawing, field polygon, NDVI/zones overlay
src/components/StatusCard.jsx traffic-light status, irrigate-by, advice, voice, I irrigated
src/components/Charts.jsx    crop-health chart, soil-water chart, weather strip (Recharts)
src/components/FieldForm.jsx crop / sowing date / soil
src/components/MyFields.jsx  saved fields list
src/components/About.jsx     method, limits, credits
src/lib/api.js               backend client
src/lib/i18n.js              interface text in 3 languages, date formatting
src/lib/storage.js           saved fields and settings (guarded localStorage)
src/lib/speech.js            browser text-to-speech
src/lib/geo.js               polygon -> GeoJSON [lon, lat], area
```
