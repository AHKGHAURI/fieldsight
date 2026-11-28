# Validation: what we checked, and what we have not

We only list checks we actually ran. Source: [PROGRESS.md](../PROGRESS.md) (dated entries) and the automated tests.

## Checked

| What | How | Result |
|---|---|---|
| Weather + reference evapotranspiration | Open-Meteo, 14 past + 7 forecast days near Faisalabad (Nov 2026) | ET0 1.9–2.9 mm/day, plausible for November |
| Sentinel-2 NDVI values | Our pipeline vs an independent script on the same scenes | Same values (e.g. 22 Aug 0.6426 vs 0.643) |
| Double-offset bug in Sentinel-2 data | Collection `sentinel-2-l2a` gave NDVI > 1 | Switched to `sentinel-2-c1-l2a`; guard for `boa_offset_applied` |
| Haze detection | 18 Sep scene (27.8 % cloud) passed the cloud mask but NDVI fell 0.65 → 0.39 and recovered | Flagged as haze automatically and ignored |
| Unreliable scene reads | 4 consecutive cold runs after the retry fix | 0 failed reads |
| Speed | Timed API calls | New field 40–63 s; same field later 0.2–0.5 s; sample fields ~0.15 s (pre-warmed) |
| AI wording can't invent numbers | Unit tests with fake model output | Any number not in the facts → rejected, template used |
| Urdu purity | Speech-to-text of generated audio (auto-detect, not forced Urdu) + a Latin-letter check on all Urdu strings | No English heard; 163 interface strings contain no English letters |
| Rules | 23 rule and advice tests (healthy, irrigate now/soon, rain coming, crop stress, weak zone, stale image, unknown irrigation history…) | All pass |
| Water balance | Tests: hot dry week, 20 mm rain resets/reduces depletion, irrigation logged today refills today | All pass |
| Season Replay | Real wheat field, season Dec 2025–Apr 2026, observed weather; tests for the simulation, rain, stress days, no future images | App 3 irrigations vs 21-day habit 6; 0 vs 6 stress days; 36 vs 217 mm lost |
| False early-season warning | Replay flagged "crop health falling" on 5–10 Dec: the previous crop being cleared | Rule fixed: NDVI drops in the first growth stage are ignored (live advice and replay) |
| Water saved card | Sugarcane sample, sowing to today, observed weather, 14-day habit | 14 vs 19 irrigations; 3,396 m³; ~33 tubewell hours (1-cusec assumption, 102 m³/h). Rupees only from the farmer's own cost per hour; no price is assumed |
| Field-edge pixels | Same 20 Nov 2026 image, zones with and without a 1-pixel (10 m) edge ring, 3 real outlines | Edge pixels are contaminated (wheat field: edge median NDVI 0.33 vs 0.63 inside). Sugarcane sample: weak share 5.6 % → 0 % (only edge pixels were "weak"). Wheat field 40.9 % → 36.7 % and old test square 41.1 % → 41.5 %: those outlines span more than one plot, so the difference is real, not an edge effect |
| Unknown irrigation history | Real sample field, no irrigation logged | Asks "When did you last irrigate?" (low confidence) instead of a false "irrigate today"; after answering → "not this week", high confidence |

## Not yet validated (and how we would do it)

| Gap | Why it matters | Plan |
|---|---|---|
| Irrigation timing vs a real farmer's practice | The model uses textbook FAO-56 values | Log one farmer's irrigations for 2–3 weeks and compare the app's dates |
| NDVI vs Copernicus Browser for several fields | Independent cross-check of the pipeline | Spot-check 3 fields × 3 dates |
| Weak-zone alerts vs what the farmer sees | Edge pixels are now left out, but an outline drawn across two plots still shows the other plot as "weak" | Walk one flagged field; in the app, ask the farmer to outline one plot of one crop |
| Urdu voice naturalness | Machine voice may sound odd to villagers | Play to 3–5 native speakers |
| Small fields | Many Punjab plots are ~1 acre (≈ 40 Sentinel-2 pixels) | Recommend grouping adjacent plots of the same crop; show lower confidence |

## Sample fields
"Sample: last season's wheat" is a real 1.6-acre field near Faisalabad. Its crop and dates come from its NDVI curve
(previous crop cleared early Dec 2025, peak 0.72 in early March, down to 0.30 by late April), not from the farmer.
The habit intervals used for comparison (wheat 21 days, sugarcane 14, cotton 15, maize 12, rice 7) are our
assumptions for Punjab and are adjustable in the app.

The other sample ("Sample: sugarcane") is a real field near Faisalabad traced on Esri imagery (2.2 acres). Its crop is
inferred from its year-round green NDVI (sugarcane); sowing and last irrigation dates are illustrative, not a
farmer's statement. Replace both with a real farmer's fields in `backend/app/data/samples.json` when available.
