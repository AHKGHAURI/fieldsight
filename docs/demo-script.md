# Demo script (about 3 minutes)

**Before going on stage**
- Open the live demo https://fieldsight-sigma.vercel.app a few minutes early (nothing to start: website and
  backend both run on Vercel). Open a sample field and tap "Listen" once, so the first request on stage is warm.
- Continue as guest, set the language to Urdu, turn the volume up.
- Timings on the live demo (28 Nov): sample fields 1–3 s, a new field about 3.5 s, first "Listen" about 6 s
  (instant after that). Earlier rehearsal on a local server (24 Nov): sample dashboard 0.4 s, wheat replay
  0.4 s, replay slider 0.6 s. Voice needs the Gemini key on the server; without it the phone's own voice is used.
- No internet on stage? Run it locally instead (README, "Run it").
- Have a backup: the screenshot in `docs/images/` and a screen recording of the flow below.

**1. The problem (30 s)**
"Farmers irrigate by habit or canal turn, not by what the crop needs. Water is scarce, advisors are few, and most apps
are in English."

**2. One tap (45 s)**
- Tap **Try a sample field** → the real field near Faisalabad opens with its crop-health map.
- Read the big card: "آپ کی فصل ٹھیک لگ رہی ہے۔ — پانی کب تک: اس ہفتے نہیں".
- Tap **Listen** → the advice is spoken in Urdu.

**3. Why it is trustworthy (60 s)**
- Scroll to the crop-health chart: every dot is a real Sentinel-2 image; grey dots are haze the app ignored.
- Water chart: "the red line is how dry the soil is; above the dashed line, irrigate". Rain and irrigation bring it down.
- "AI only rewrites computed facts. If it changes a number, we throw it away and use our own text."
- "If we don't know when you last irrigated, we ask instead of guessing." (Show the question on a field with no history.)

**4. Season Replay: the proof (45 s)**
- Back → **Sample: last season's wheat**. "This is a real field near Faisalabad. We replayed last season with the
  weather that actually happened."
- Read the green card: "Following the app: 3 irrigations. Watering every 21 days: 6. About 1,450 m³ saved."
- Point at the chart: the grey habit line crosses the 'needs water' line twice — the crop was thirsty; the red app
  line waters just in time.
- Move the habit slider to 14 days: "no stress now, but 9 irrigations and most of the water drains below the roots."

**5. Over the season (20 s)**
- Field diary: one entry per day, a 30-day colour strip, kept per crop season.
- Daily reminder at the farmer's chosen time.

**6. Close (15 s)**
"Free satellite data, UN FAO water science, and advice spoken in the farmer's own language: it works on any phone
browser today."

**Likely judge questions**
- *How accurate is it?* → docs/validation.md: what we checked and what is not validated yet.
- *Small fields?* → 10 m pixels; under ~2 acres confidence drops; group adjacent plots.
- *Isn't the replay a best case?* → Yes: it uses real weather instead of forecasts and assumes the farmer acts the
  same day; we say so on the screen. The habit interval is a slider, so any schedule can be compared.
- *Cost?* → Sentinel-2 and Open-Meteo are free; AI wording and voice have free tiers and fall back to templates and
  the phone's own voice.
