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
| Unknown irrigation history | Real sample field, no irrigation logged | Asks "When did you last irrigate?" (low confidence) instead of a false "irrigate today"; after answering → "not this week", high confidence |

## Not yet validated (and how we would do it)

| Gap | Why it matters | Plan |
|---|---|---|
| Irrigation timing vs a real farmer's practice | The model uses textbook FAO-56 values | Log one farmer's irrigations for 2–3 weeks and compare the app's dates |
| NDVI vs Copernicus Browser for several fields | Independent cross-check of the pipeline | Spot-check 3 fields × 3 dates |
| Weak-zone alerts vs what the farmer sees | Field edges (roads, neighbours) can lower edge pixels | Walk one flagged field; shrink the boundary ~10 m before counting zones |
| Urdu voice naturalness | Machine voice may sound odd to villagers | Play to 3–5 native speakers |
| Small fields | Many Punjab plots are ~1 acre (≈ 40 Sentinel-2 pixels) | Recommend grouping adjacent plots of the same crop; show lower confidence |

## Sample field
The sample ("Try a sample field") is a real field near Faisalabad traced on Esri imagery (2.2 acres). Its crop is
inferred from its year-round green NDVI (sugarcane); sowing and last irrigation dates are illustrative, not a
farmer's statement. Replace it with a real farmer's field in `backend/app/data/samples.json` when available.
