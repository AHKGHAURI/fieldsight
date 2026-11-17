# Frontend (React + Vite + Leaflet)

Satellite map where the farmer draws their field. Later milestones add the field dashboard, charts, status card and Urdu voice.

## Run (development)
Requires Node.js 20+. Start the backend first (see `../backend/README.md`), then:

```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Requests to `/api/*` are proxied to the backend on port 8000 (`vite.config.js`).

## Other commands
- `npm run lint` checks the code (oxlint).
- `npm run build` creates a production build in `dist/`. Set `VITE_API_BASE` to the deployed backend URL.

## Structure
```
src/App.jsx                 page layout, field info panel, server status pill
src/components/FieldMap.jsx Leaflet map, Esri imagery basemap, Geoman polygon drawing
src/lib/geo.js              polygon -> GeoJSON [lon, lat], area in acres, pixel count
src/lib/api.js              backend API client
```
