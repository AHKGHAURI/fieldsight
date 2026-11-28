# Progress Log — FieldSight (formerly Fasal Nigehbaan), Satellite Crop Advisor

Resume point: read the latest entry, then "Next steps".

## Environment
- Windows 10, Python 3.13.9, git 2.52.
- Node.js v26.13.1 LTS + npm 11.20.0 installed 2026-11-15 via official MSI from nodejs.org
  (SHA-256 verified), at `C:\Program Files\nodejs`. Already-open terminals need a restart to see it on PATH.
- Scratch tests live **outside** the competition repo in `X:\STUDY\Hackathon\scratch_tests` (own venv), per the
  hackathon rule that core code is written Nov 16–28.
- Scratch venv packages (verified import): rasterio 1.5.2 (GDAL 3.12.2), pystac-client 0.9.1, numpy 2.5.4,
  shapely, pyproj, httpx, pillow. rasterio installed fine on Python 3.13 — no need for 3.12.

## 2026-11-15 — M0 feasibility tests

| Test | Result | Time | Decision / notes |
|---|---|---|---|
| A Weather + ET0 (Open-Meteo) | **PASS** | ~1 s | 21 days (14 past + 7 forecast), ET0 1.9–2.9 mm/day near Faisalabad, plausible for November |
| B STAC NDVI (Earth Search) | **PASS** (after fix) | 5 s search + 51 s reads for 25 scenes | 23/25 scenes clear over 120 days; NDVI 0.39–0.65; PNG shows within-field variation |
| C CDSE statistics | not run | – | Optional; needs a Copernicus account |
| D Urdu TTS | not run | – | Needs a provider key + native listener |
| E LLM advisory | not run | – | Needs a Gemini key |

### Important finding: double offset bug (Test B)
- Collection `sentinel-2-l2a`: pixels already have the −1000 offset removed (`earthsearch:boa_offset_applied: true`),
  but `raster:bands` metadata still says `offset: -0.1`. Applying it gives NDVI > 1 (we saw 1.1–1.37).
- Collection `sentinel-2-c1-l2a`: raw pixels are exactly +1000 higher and the metadata offset is correct.
- **Decision:** use `sentinel-2-c1-l2a`; read scale/offset from metadata; set offset = 0 whenever
  `boa_offset_applied` is true (guard).

### Other observations
- Sep 18 scene (27.8 % cloud) passed the SCL mask but NDVI dropped 0.65 → 0.39 and recovered → haze.
  Confirms the PDF's cleaning rule (flag drops > 0.2 that recover) is needed.
- Speed: 9–20 s per scene read from Pakistan to AWS us-west-2; 51 s total with 8 threads.
  Above the 15 s target → in M2 use: 16 threads, 90-day default window, cloud pre-filter, per-scene cache
  (each past scene never changes, so only new scenes are read on repeat analyses), precomputed demo fields.
- Test polygon (73.199–73.201 E, 31.299–31.3008 N) is a guessed square, probably spans several plots.
  Replace with real field boundaries for demo fields.

## 2026-11-15 — Git and GitHub setup (local only, NOT pushed)
- GitHub CLI 2.104.0 installed via official MSI (SHA-256 verified), `C:\Program Files\GitHub CLI\gh.exe`.
- Local repo initialised: README (with credits table), CONTRIBUTING (branch workflow), `.env.example`,
  `.gitignore`, `.gitattributes`, backend/ frontend/ docs/ placeholders.
- Branches: `main`, `develop`, `feature/satellite-engine`, `feature/water-balance`, `feature/advisor-voice`,
  `feature/frontend-map` (all from the same first commit).
- PC clock is Pakistan time (+0500). Git Bash `date` shows a wrong "PST" label; trust `git log` dates.
- Decisions (user): repo **private**, name **fasal-nigehbaan**, created via gh CLI.
  **Push waits until Nov 16** so the history starts inside the build window. Teammate usernames to be asked
  after setup. Free private repos can't enforce branch protection, so "no direct pushes to main" is a team rule.

## 2026-11-16 — Repo published + M1 skeleton
- First commit re-created on Nov 16 00:11 PKT; private repo https://github.com/AHKGHAURI/fasal-nigehbaan
  created; `main`, `develop`, 4 `feature/*` branches pushed. Default branch stays `main` (what judges see);
  pull requests should target `develop`.
- M1 built on `feature/m1-skeleton` (PR into `develop`):
  - backend: FastAPI app, `/api/health` (satellite + weather live checks; LLM/TTS report "fallback" without keys),
    CORS for the Vite dev server, pinned `requirements.txt`, 3 offline pytest tests (pass).
    Live check: satellite ok (~1.1 s), weather ok (~1.5 s), `/docs` HTTP 200.
  - frontend: Vite + React 19, react-leaflet 5, Leaflet-Geoman 2.20.6, Esri World Imagery basemap.
    Draw one field polygon -> GeoJSON in [lon, lat] order, area in acres, approx. 10 m pixel count,
    warning below 2 acres, "use my location", server status pill, phone layout. Lint and build pass.
    Browser test: drew a polygon; logged coords [73.08, 31.42] (correct order); 105.0 acres matched manual calc.
- Dev servers: backend `uvicorn app.main:app --port 8000` (from backend/), frontend `npm run dev` (port 5173).

## 2026-11-16 — M2 satellite engine (branch `feature/satellite-engine`, committed locally, NOT pushed)
- Branch fast-forwarded onto `feature/m1-skeleton` (PR #1 still open/unmerged).
- New: `geo.py`, `timeseries.py`, `cache.py`, `satellite.py`, `schemas.py`; `POST /api/analyze` returns the NDVI part.
- Accuracy: values identical to Day-1 Test B (e.g. Aug 22 0.6426 vs 0.643); Sep 18 haze auto-flagged.
- Bugs found and fixed during live tests:
  1. Persistent per-process read failures (`TIFFReadEncodedTile() failed`). Cause: GDAL keeps a corrupt
     downloaded block in memory, so same-process retries fail instantly. Fix: retries add `?attempt=N` to the
     URL (new file for GDAL; S3 ignores it), 3 attempts with backoff; `VSI_CACHE` off; 12 threads.
     Result: 0 failures in 4 consecutive cold runs.
  2. `boundless=True` reads were ~50 % slower; now only used when the field touches a tile edge.
  3. Swapped [lat, lon] was accepted (analysed the Arctic). Now rejected with a clear message
     when the swapped point falls in Pakistan.
  4. Warm runs were still 10-16 s because STAC search takes 5-10 s from Pakistan; search results now
     cached 6 h.
- Timing (API, 25 scenes, 120 days): first analysis 63 s; later same day 0.5 s; repeat 0.23 s.
  First-analysis time is network latency to AWS us-west-2; expect much faster from a US/EU host.
  Mitigations still planned: precompute demo fields (M7), progress message in UI.
- Tests: 20 unit tests pass (cleaning, haze, trend, cache, geometry, offset guard, swapped coords).

## 2026-11-16 — M2 pushed; M3 weather + water balance (branch `feature/water-balance`, local only)
- M2 pushed; PR #2 (satellite engine) is stacked on PR #1. Merge #1, retarget #2 to develop, merge #2.
- M3: `weather.py` (Open-Meteo, up to 92 past days + 7-day forecast, 1 h cache, gap filling),
  `waterbalance.py` (PDF 5.3 bucket model), `water.py` glue, `data/crops.json` (PDF values, editable).
  `/api/analyze` now runs satellite and weather in parallel; one failing engine no longer fails the request.
- Fixed: daily cache key now includes every request input (crop, sowing, soil, irrigations).
  Before, changing the crop on the same day would have returned stale results.
- Tests: 40 pass (20 new: hot dry week -> irrigate in 2 days; 20 mm rain resets / reduces depletion by 16 mm;
  light shower ignored; I-irrigated reset; partial depth; TAW cap; Kc stage boundaries; weather gap fill).
- Live (test field, Nov 16): wheat sown Nov 1 -> 16 mm depleted of 60 mm RAW, no irrigation this week;
  sugarcane irrigated 10 days ago on sandy soil -> irrigate by Nov 20, ~40 mm; future sowing -> 422.
- **Findings for agronomy review (PDF Phase 7 sense check):**
  1. Wheat's traditional first irrigation at ~20-25 DAS (crown root) is stage-driven, not water-driven;
     the water-only model will not predict it. Team decision: add stage reminders or explain the difference.
  2. If sowing is > 92 days ago and no irrigation is reported, the bucket start is assumed full 92 days back,
     which usually ends in "irrigate now". A note is returned; M5 rules should mark this as low confidence.

## 2026-11-16 — M4 zones + map overlay (branch `feature/zones-overlay`, from M3; local only)
- `zones.py`: percentile zone map (PDF 5.2). The **reported weak area** uses pixels > 0.1 below the median,
  because a percentile split is always ~20 %, so PDF rule R3 (> 25 %) could never fire.
- `overlay.py`: reprojects the UTM window to EPSG:4326 (UTM grid is rotated ~1 degree at 73 E), absolute NDVI
  colour scale (0-0.8) so dates compare, zone colours; transparent outside the field / clouds.
- `GET /api/ndvi-image` (from scene cache; also usable by the replay slider); `zones` block in `/api/analyze`.
- Tests: 53 pass (13 new: weak corner location and share, scattered/centre/south/east, small gap ignored,
  > 25 % share possible, percentile split, reprojection bounds, PNG transparency).
- Live: test field -> weak area 35.5 %, NDVI 0.33 vs 0.74, "scattered". Overlay checked on the satellite map:
  lines up exactly with the drawn polygon; weak patches sit on plots that look bare in the basemap.
- Gotcha: switching git branches while `npm run dev` runs made Vite restart without its config (lost the
  `/api` proxy). Restart the dev server after switching branches.

## 2026-11-16 — M5 rules + advice (branch `feature/advisor-voice`, from M4; local only)
- `rules.py`: R1-R6 + confidence -> facts JSON (PDF 5.5). Reasons are codes + numbers, so wording can't
  change numbers. R4 turns "irrigate soon" into "wait for rain" (yellow). Unknown irrigation history -> low confidence.
- `advisor.py`: template advice in Urdu, Roman Urdu and English (no API key needed); it is the fallback for any LLM.
- `/api/analyze` now returns `status`, `confidence`, `facts`, `advice` {ur, roman_ur, en}.
- Tests: 88 pass. 16 rule scenarios (PDF asks for 10+), plus a check that the advice in all 3 languages uses
  only numbers from the facts. A test caught a bug: facts carried a weak zone even when R3 did not fire,
  so an LLM could have mentioned it. Fixed.
- Live (test field): young wheat -> yellow (uneven), no water this week, high confidence; sugarcane with
  unknown history -> red, irrigate today ~80 mm, **low** confidence + "press I irrigated"; same field irrigated
  10 days ago -> next water around 20 Nov, high confidence. 29-50 words per advice.
- **Not done yet:** Urdu text must be reviewed by a native speaker (PDF Test E).

## 2026-11-16 — LLM wording (Test E), same branch
- User added Gemini + Groq keys to `PROJECT/.env` (git-ignored). Both verified by listing models.
  Models chosen from those lists: `gemini-3.5-flash`, Groq `openai/gpt-oss-120b` (overridable in .env).
- `llm.py`: Gemini -> Groq -> template. Each language is checked: numbers only from facts (Urdu digits
  converted), 15-110 words, right script. `ADVICE_USE_LLM=false` switches to templates only.
- First live run: guard rejected all Gemini texts (they added image date 15 Nov, raw NDVI 0.5914, today's date);
  Groq passed but **both models read status "yellow" as the crop being yellow**. Fix: the model now sees only
  crop, days after sowing, alert in words, confidence and the reason list. Gemini thinking set to "low"
  (5.0 s -> 2.5 s on a short prompt).
- Second live run: Gemini text passed in all 3 scenarios and languages, no colours, numbers correct.
  Fresh analysis ~10-12 s with LLM (0.3 s cached).
- **For the Urdu reviewer:** Gemini mixes English words ("crop health check karein", "پیچز"), has a typo
  (معائن -> معائنہ) and some stiff phrases. Compare `advice.template` with the Gemini text and choose; set
  `ADVICE_USE_LLM=false` if the templates are better.
- Tests: 97 pass (9 new, fake providers, offline).
- Idea for M6: show template advice instantly and fetch LLM wording in the background (hides the ~10 s).

## 2026-11-16 — M6 frontend dashboard (branch `feature/frontend-map`, from advisor branch; local only)
- Backend: `use_llm` flag on `/api/analyze` and new `POST /api/advice` (rewords facts; 422 on unknown reason codes).
  The app shows template advice at once and swaps in the LLM wording. 102 backend tests pass.
- Frontend: home (draw / locate / form / My fields), dashboard (status card, irrigate-by, advice, Listen,
  I irrigated, overlay switch + legend, crop-health and soil-water charts, weather strip), About page,
  3 languages with RTL + Nastaliq font for Urdu, big-text mode, server dot. Recharts 3.10.1 added.
- "I irrigated" and My fields are kept in localStorage (no server state); irrigations are sent with each analysis.
  (The PDF lists a `/api/irrigated` endpoint; that needs server storage and accounts, so it was not built.)
- Browser-tested: saved field -> card 5.9 s, LLM wording +4.6 s; overlay, layer switch, 3 charts, 7 weather days;
  I irrigated: "20 Nov" -> "Not this week" in 0.5 s, saved and button disabled; Urdu RTL + Nastaliq; big text;
  phone width 375 px with no horizontal scroll; drawing a new field -> form -> first analysis.
- Fixed while testing: "1 days old" plural; untranslated form labels; UTC day shift in the water chart range;
  first-time message said "up to a minute" but the real run took **139 s** (7 reads needed a retry, Gemini timed
  out once and Groq answered). Message now says 1-2 minutes.
- Findings: this browser has **no Urdu voice** (en-GB / en-US only), which the app reports, so a server TTS is needed.
  JS bundle is 312 KB gzipped (Recharts); code-split later.

## 2026-11-16 — Urdu voice (PDF Test D), same branch `feature/frontend-map`
- Tried Gemini TTS models on the user's key: `gemini-3.8-flash-tts` (WAV), `-lite-tts` (WAV) and
  `2.5-flash-preview-tts` (raw PCM). **Objective check:** transcribed the audio back with Groq Whisper.
  The full model matched the Urdu text word for word; lite misheard توجہ as تبجہ. Chosen: full, with lite as fallback.
- `tts.py` + `POST /api/tts`: WAV out (raw PCM gets a WAV header), disk cache per text, 1200-char limit,
  503 without a key so the app falls back to the browser voice. Health check reports the TTS models.
- Live: a real 46-word Gemini Urdu advice became 25.5 s of audio in 12 s (0.4 s cached). The Whisper transcript
  matched completely, with numbers spoken as Urdu words (269, 35.5, 20 Nov).
- Found while testing: Gemini wrote "20 November" in **Latin letters inside the Urdu advice**. The check now
  rejects Latin letters in Urdu text (also catches "NDVI"); the next Gemini text said "20 نومبر".
- Frontend: Listen plays server audio ("Preparing voice…" first, about 10 s); Roman Urdu reuses the Urdu audio
  (replay 0.1 s, no new request); browser voice only as fallback. Browser-tested with a real click.
- Note: `localhost` from Python/curl on this PC adds ~2 s (IPv6 tried first); 127.0.0.1 is 0.4 s. The app's
  Vite proxy already uses 127.0.0.1.
- Limits: the WAV is ~1.1 MB per advice (about 48 KB/s), which is heavy on slow mobile data; compressing it
  needs an extra encoder. **A person still has to listen on a real phone** for naturalness (Test D).
- Tests: 113 pass (11 new for TTS and the Urdu Latin-letter check).

## 2026-11-16 — Fix: English spoken in the Urdu voice (reported by user)
- **Bug:** the Urdu audio began with "Read this Urdu farming advice slowly…". The English style instruction sent
  before the text was being spoken. **My earlier check missed it:** Whisper was forced to `language=ur`, so it
  dropped the English part from the transcript. Re-checked the old audio with auto-detect: the English was there.
- Fix: TTS now receives **only the advice text** (no instruction); cache version bumped to v2 and old audio deleted.
  Regression test checks the request body contains nothing but the text.
- Verified: 3 real advices spoken and transcribed with Whisper **auto-detect** (it writes spoken Urdu in
  Devanagari); no English heard in any of them.
- Same report, wording: Gemini Urdu still used English words in Urdu script (کمزور پیچز = "patches"), plus
  "20 November" in Latin letters (that one came from a result cached before the Latin-letter check; daily cache cleared).
  Prompt now asks for plain village Urdu with examples; the check rejects common English loanwords in Urdu
  script (پیچز، چیک، ہیلتھ، کراپ، فیلڈ…) and English words in Roman Urdu (check, crop, health, patches…).
  All template strings scanned: pure. Live: Gemini Urdu/Roman Urdu passed as pure ("کمزور حصے", "فصل کی صحت").
- Tests: 118 pass. The final click-to-listen test in the browser could not be redone because the pane was hidden
  (frontend unchanged by this fix).
- **Lesson:** when checking audio with speech-to-text, never force the expected language.

## 2026-11-16 — Pushed M3-M6 + voice
- Checked first: `.env` never committed on any branch; no key-like strings in tracked files.
- Pushed `feature/water-balance`, `feature/zones-overlay`, `feature/advisor-voice`, `feature/frontend-map`.
- Stacked PRs: #1 (M1 -> develop), #2 (M2), #3 (M3), #4 (M4), #5 (M5), #6 (M6 + voice), each based on the
  previous branch. **Merge in order #1 -> #6**; after each merge, change the next PR's base to `develop`.
  Nothing is merged into `develop` yet: teammates should start from `feature/frontend-map`.

## 2026-11-23 — Judge review + P1 fixes (branch `feature/server-accounts`, local only)
- New: daily reminder (notification at a chosen time + "today's check" banner), field diary (one entry per checked
  day, 30-day strip, grouped by crop season), redesigned water chart (bands, forecast, today, irrigation markers,
  translated labels, plain-language help).
- Fixes: port 8000 served a stale cached app (index.html now `no-cache`, hashed assets immutable); "I irrigated"
  today still said "irrigate today" (today counts once logged); daily result cache versioned (`RESULT_VERSION`).
- Judge-style review scored 67/100. P1 done:
  1. **Unknown irrigation history**: no irrigation logged since sowing + model already dry → no red alarm; asks
     "When did you last irrigate?" (form field + inline question on the status card), low confidence.
  2. **Sample field** (`backend/app/data/samples.json`, real 2.2-acre field near Faisalabad, sugarcane inferred from
     NDVI): `/api/samples`, warmed at start-up and every 3 h (`WARM_SAMPLES`); "Try a sample field" opens in ~0.15 s.
  3. **No English in Urdu mode**: About page in 3 languages, legends, status pill, note codes, error text;
     163 Urdu strings contain no Latin letters.
  4. README rewritten; docs/validation.md, docs/demo-script.md, screenshot; unused env keys removed.
- Tests: 161 pass. Verified in the browser: sample flow, ask-last-irrigation flow, Urdu dashboard.
- Next: Season Replay screen (P2), edge-pixel trimming, water-saved metric, deploy a public URL, replace the sample
  with a real farmer's field.

## 2026-11-24 — Season Replay (P2), same branch, local only
- `/api/replay` (`replay.py`, `waterbalance.simulate_season`): season from sowing to end day by day with observed
  weather; policy "app" (irrigate when deficit reaches RAW) vs "fixed" (every N days, per-crop default in
  crops.json `habit_interval_days`: wheat 21, sugarcane 14, cotton 15, maize 12, rice 7). Same depth per irrigation
  (default 75 mm); reports irrigations, water, water lost below roots, stress days, m³ saved, weekly snapshots.
  Weekly NDVI warnings re-clean the series truncated at each week (no future images). Daily-cached.
- Rule fix found by the replay: NDVI drops in the initial stage are ignored (previous crop / land preparation).
  `RESULT_VERSION` 4.
- New sample "last season's wheat" (real 1.6-acre field, wheat signature in NDVI: cleared early Dec 2025, peak
  0.72 early Mar, 0.30 late Apr). Replay: app 3 irrigations vs 21-day habit 6; 0 vs 6 stress days; 225 mm /
  ~1,450 m³ saved. Warmed at start-up with the sugarcane sample.
- Frontend: Season Replay screen (summary, 3 stats, debounced sliders, soil-water chart app vs habit, crop-health
  chart with warnings, weekly list, limits), dashboard button, replay sample opens straight into it. Urdu: 199
  strings, no Latin letters; Urdu replay screen checked in the browser.
- Tests: 171 pass. First real replay ~9 s; cached ~1–2 s.

## 2026-11-24 — Edge-pixel trimming for zones (same branch, local only)
- `zones.interior_mask`: pixels with any of their 8 neighbours outside the field or cloud-masked are left out of
  zones (the zones map leaves them uncoloured). Under 20 inner pixels → zones not reported (`n_inner_pixels`).
  `n_pixels` stays the whole field (confidence). `RESULT_VERSION` 5.
- Same-image comparison on 3 real outlines: edge pixels are contaminated (wheat field edge median 0.33 vs 0.63
  inside); sugarcane sample weak share 5.6 % → 0 %. Wheat field (36.7 %) and old test square (41.5 %) still
  flagged: their outlines span more than one plot. Correction to the judge review: the 41 % "weak patch" was the
  multi-plot outline, not edge pixels.
- Tests: 174 pass (road-like edge ring not a weak patch, cloud-hole rim trimmed, small field → no zones).

## 2026-11-24 — Water-saved metric (same branch, local only)
- Replay summary adds `saved_irrigations` and `saved_pump_hours` (`PUMP_M3_PER_HOUR`, default 102 = 1 cusec).
  `RESULT_VERSION` 6.
- Dashboard card "Water saved this season" (season-so-far replay): irrigations app vs habit, m³, tubewell hours;
  rupees only if the farmer enters their cost per pumping hour (kept in this phone's settings). Same figures on the
  Season Replay screen. Live samples also warm their season-so-far replay (card 9.4 s → 1.5 s).
- Sugarcane sample: 14 vs 19 irrigations, 3,396 m³, ~33 pump hours. Urdu card checked: no Latin letters (208 strings).
- Tests: 174 pass.

## 2026-11-24 — Deploy prep + demo rehearsal (same branch, local only)
- Hosting: Hugging Face free tier no longer runs Docker Spaces (needs PRO; nothing was created). Chosen: website on
  Vercel (`frontend/vercel.json`), backend on Render free (`render.yaml`, Oregon, 1 analysis at a time). Cold warm-up
  of both samples peaked at 188 MB (limit 512 MB). Dockerfile: VOLUME line removed. Guide: docs/deploy.md.
- Rate limit behind a proxy uses the proxy-appended X-Forwarded-For entry (`TRUSTED_PROXY_HOPS`), not the
  client-supplied first one.
- Rehearsal of docs/demo-script.md on the production build found and fixed: replay slider 7.5 s (past-season
  weather re-downloaded: now cached 30 days in `weather_past`) → 0.6 s; first "Listen" 7.2 s (warm-up now prepares
  the sample's Urdu audio) → 0.1 s; console 404 for optional /farm.jpg (photo now opt-in).
- Tests: 177 pass. Not deployed yet: needs push, Render Blueprint (user) and `vercel login` (user).

## 2026-11-25 to 2026-11-28 — Public demo, rename, final release
- Live, all on Vercel's free plan: website https://fieldsight-sigma.vercel.app, backend
  https://fieldsight-api.vercel.app (serverless Python; libexpat copied at build for rasterio; cache and database
  in `/tmp`; sample data shipped in `backend/app/data/seed`). Render, Railway and Hugging Face needed a card or PRO;
  the PC + Cloudflare/ngrok tunnel setups stay as fallbacks (docs/deploy.md).
- Renamed to **FieldSight** (app and repo `AHKGHAURI/fieldsight`); repo made public after a history scan for secrets.
- Merged the Punjab look (light/dark/auto theme, farmer-friendly charts) with the server-accounts work.
- Final state on `main` (28 Nov): 185 backend tests pass, frontend lint (2 warnings) and build pass, both Vercel
  projects deploy from `main`. All feature branches merged and deleted; history kept in commits and PRs.

## Next steps (after the hackathon)
- Keep accounts on a persistent database for the hosted demo (Vercel `/tmp` is wiped between instances).
- Calibrate crop factors and soil water locally; model canal turns (warabandi); server push for reminders.

## Next steps as written on Nov 16 (kept for the record)
0. ~~Push on Nov 16~~ done. ~~Invite teammates~~ done 2026-11-16: arfazia, izzahahmed, MAnasKamran,
   Hanizakkk invited with **write** access (pending until each accepts the email invite or visits
   https://github.com/AHKGHAURI/fasal-nigehbaan/invitations). Roles per CONTRIBUTING.md still to be assigned.
0b. **Old plan, kept for reference:** re-create the first commit so it's genuinely dated Nov 16
   (`git commit --amend --reset-author --no-edit`, then re-point develop/feature branches), then
   `gh repo create fasal-nigehbaan --private --source . --push`, push all branches, set `develop` as the
   default branch for PRs, ask the user for teammate usernames, invite them as collaborators.
1. M1: backend/ FastAPI skeleton with `/health`; frontend/ Vite + React scaffold.
2. ~~Decide on Node.js install~~ — done (v26.13.1 LTS).
3. User: optionally get a Gemini key (aistudio.google.com) for tests D/E; I'll say where to paste it.
4. Optional: spot-check 2–3 NDVI dates in Copernicus Browser vs the table above.
