# Deploying the public demo

## Live now (since 27 Nov 2026): everything on Vercel, no laptop needed
- Website: https://fieldsight-sigma.vercel.app (Vercel project `fieldsight`, root `frontend`)
- Backend: https://fieldsight-api.vercel.app (Vercel project `fieldsight-api`, root `backend`, FastAPI preset)
- Both follow branch `feature/server-accounts` (switch to `main` after merging); every push redeploys them.

Backend on Vercel (serverless Python, Hobby plan: 300 s per request, 2 GB memory):
- `backend/index.py` is the entrypoint. A build step (`backend/vercel.json`) copies `libexpat.so.1` from Vercel's
  build machine, because rasterio's Linux wheel needs it and the Python runtime lacks it; `index.py` loads it first.
- With `VERCEL=1` the cache and database live in `/tmp` (not kept between instances): **accounts are demo-only
  there**; guest mode, samples, analysis, voice and Season Replay all work. The sample fields' satellite data ships
  in `backend/app/data/seed`, so samples never download satellite images.
- Settings in `fieldsight-api`: `TRUST_PROXY=true`, `CORS_ORIGIN_REGEX`, and secrets `ADVICE_SIGNING_KEY`,
  `GEMINI_API_KEY`, `GROQ_API_KEY` (keys are trimmed, so a trailing newline from pasting is harmless).
- Website setting in `fieldsight`: `VITE_API_BASE=https://fieldsight-api.vercel.app` (type **Config**).
- Measured: new field 3.5 s (vs 40-60 s from Pakistan), samples 1-3 s, first voice ~6 s.

---

## Earlier setups (kept as fallbacks)


## Used now: this PC + Cloudflare quick tunnel (no account, no card)
Render and most free hosts now ask for a card; Hugging Face's free tier no longer runs Docker. So the demo runs on
this PC and is shared through a free Cloudflare quick tunnel. The backend serves the website and the API together,
so there is **one public link** (no Vercel, no CORS).

1. Once: put `cloudflared-windows-amd64.exe` (official release, github.com/cloudflare/cloudflared) at
   `..\tools\cloudflared.exe` (a `tools` folder next to the project folder).
2. From the project folder:
   `powershell -ExecutionPolicy Bypass -File scripts\start-public-demo.ps1`
   It builds the website, starts the server in its own window and prints the `https://….trycloudflare.com` link.
3. Share that link. It works only while the PC is on and both windows are open; it **changes on every restart**.
   Keep the PC plugged in and set to never sleep. Start it 5+ minutes before judges look.

Tested 27 Nov 2026 through the public link: dashboard 0.4 s, voice 0.8 s, Season Replay 0.4 s, slider 0.8 s.

### Fixed backend address with ngrok (in use since 27 Nov)
Live: website https://fieldsight-sigma.vercel.app → backend https://condiment-sleek-badness.ngrok-free.dev
(Vercel `VITE_API_BASE`, type **Config**). After a PC restart: `scripts\start-public-demo.ps1 -NoTunnel`, then in the
ngrok folder `.\ngrok.exe http --url=https://condiment-sleek-badness.ngrok-free.dev 8000`. Nothing to redeploy.
Free plan: 1 GB data per month (resets on the 1st), no time limit; one demo visit ≈ 0.13 MB, plus 0.5 MB per voice play.

The Cloudflare quick-tunnel link changes on every restart. ngrok's free plan (no card) gives one **static domain**
that never changes, so Vercel's `VITE_API_BASE` is set once.
1. Sign up at ngrok.com, download ngrok for Windows, then in your own terminal:
   `ngrok config add-authtoken <your token>` (from the ngrok dashboard; never commit or share it).
2. ngrok dashboard → **Domains** → claim the free static domain (e.g. `something.ngrok-free.app`).
3. With the app server running on port 8000: `ngrok http --url=https://<your-domain> 8000`
4. Vercel → Settings → Environment Variables → `VITE_API_BASE` = `https://<your-domain>` → Redeploy (once).

ngrok's free plan shows a browser warning page unless a request carries `ngrok-skip-browser-warning`; the app sends
it on every call (`frontend/src/lib/http.js`) and loads map images through the same helper.

### Website on Vercel: https://fieldsight-sigma.vercel.app
The website is also on Vercel (project `fieldsight`, root `frontend`, production branch `feature/server-accounts`,
switch to `main` after merging). Its API address comes from the Vercel environment variable `VITE_API_BASE`
(the tunnel link). The backend allows it through `CORS_ORIGIN_REGEX` (set by `start-public-demo.ps1`).
**When the tunnel link changes:** Vercel → fieldsight → Settings → Environment Variables → edit `VITE_API_BASE`
→ Deployments → ⋯ on the latest → Redeploy (Vercel may ask for an email code). Pushing to the production branch
also redeploys. Tested 27 Nov through the Vercel address: dashboard 1.4 s, voice 1.2 s, replay 0.5 s, no errors.

---

## Alternative: Vercel (website) + Render (backend)

The website runs on **Vercel**; the Python backend runs on **Render** (free plan, Docker, built from this private
GitHub repo, so the code stays private). The website calls the backend URL directly (CORS), so slow first analyses
never hit a proxy timeout.

```
phone browser ──► https://<project>.vercel.app                     (React app, static)
             └──► https://fieldsight-api.onrender.com/api/*      (FastAPI in Docker, Oregon)
```

(Hugging Face Spaces was the first plan, but its free tier no longer runs Docker Spaces; it needs PRO.)

## 1. Backend: Render (free)
1. Render dashboard → **New → Blueprint** → connect GitHub and allow access to `AHKGHAURI/fieldsight` (renamed from `fasal-nigehbaan` on 28 Nov 2026).
2. Pick the repo; Render reads [`render.yaml`](../render.yaml) (service `fieldsight-api`, Docker, free,
   Oregon, branch `feature/server-accounts` — change to `main` after merging).
3. When asked, fill `CORS_ORIGINS` with the Vercel URL (you can add it after step 2.3) and, optionally,
   `GEMINI_API_KEY` / `GROQ_API_KEY`. `ADVICE_SIGNING_KEY` is generated by Render.
4. Wait for "Live", then open `https://<service>.onrender.com/api/health`.

Free-plan limits:
- **Sleeps after 15 minutes without visitors**; the next visit takes about a minute to wake, and the sample
  fields are then re-analysed in the background (cache and accounts are not kept across restarts or deploys).
  On demo day open the site 10+ minutes before presenting.
- 512 MB memory: we run one analysis at a time (`MAX_CONCURRENT_ANALYSES=1`). A cold warm-up of both samples
  peaked at ~190 MB in our test.

## 2. Website: Vercel
1. `vercel login` (once).
2. From `frontend/`:
   `vercel deploy --prod --build-env VITE_API_BASE=https://<service>.onrender.com`
   (build settings in `frontend/vercel.json`).
3. Put the resulting `https://<project>.vercel.app` into Render's `CORS_ORIGINS` (Render → service →
   Environment), then redeploy the backend.

## Updating
- Backend: push to the branch Render follows (auto-deploy).
- Website: run the `vercel deploy --prod ...` command again.
