# Live windows and interactive widgets: feed map (Dec 28 2026)

Every feed below was tested from this container on Dec 28: it's free, read-only and needs no key unless marked.

The owner's rules apply:
- interactive widgets must be different from existing tabs (no mini globe, no mini timeline);
- the interaction must be the content;
- an idea must not repeat something already on Parallax;
- launches and asteroid passes were rejected ("today in space").

## A. Feeds by goal

| Feed (tested) | What changes, and how often | Licence or terms | Goals | Personal? |
|---|---|---|---|---|
| **NASA Mars raw images**: `mars.nasa.gov/rss/api/?feed=raw_images&category=mars2020&feedtype=json` and the Curiosity `raw_image_items` API | New rover photos most days (Perseverance sol 2081, taken Dec 28 03:15 UTC; Curiosity sol 5112, Dec 23) | NASA images; credit "NASA/JPL-Caltech" | Mars, Life beyond Earth | no |
| **USGS earthquakes**: `earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson` | Real time, every minute (36 quakes of M2.5+ in 24 hours) | US public domain | Earthquake early warning | **yes**: quakes near you |
| **NOAA Mauna Loa CO2, daily**: `gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.txt` | Daily (431.31 ppm on Dec 27 2026), series since 1974 | NOAA public; cite NOAA GML | Carbon removal | no |
| **UK Carbon Intensity**: `api.carbonintensity.org.uk/generation` (also regional, by postcode, with a 48-hour forecast) | Every 30 minutes (now: wind 67.4%, nuclear 15.8%, gas 14.8%) | CC BY 4.0 (National Grid ESO) | Grid storage, Small modular reactors | **yes**: your region (UK) |
| **EIA hourly grid data** (US), free key | Hourly, by balancing authority and fuel | US public domain; free key | Grid storage, Small modular reactors | **yes**: your US grid |
| **OpenAQ v3**, free key (tested: answers 401 without a key) | Hourly PM2.5 by station | Free key; each station's own licence | Clean air | **yes**: your city |
| **CelesTrak**: `celestrak.org/NORAD/elements/gp.php?GROUP=last-30-days&FORMAT=json` | Daily (174 objects launched in the last 30 days) | Free; credit CelesTrak | Clean orbits | no |
| **ClinicalTrials.gov API v2**: studies by condition, filtered on first-posted date | Daily (for example, 3 new malaria trials posted since Dec 14) | US government; free | Malaria, TB, Alzheimer's, Cancer test, Aging, Spinal cord, BCI, Sight, Superbugs, Pandemics | no |
| **arXiv API** (quant-ph, cond-mat.supr-con, cs.RO, physics.plasm-ph …) and **bioRxiv API** | Daily preprints with **real submission dates** | arXiv metadata CC0; bioRxiv metadata free | Quantum computing, Superconductors, Quantum internet, Humanoid robots, Fusion, Batteries, Connectome | no |
| **WHO Disease Outbreak News** (API) | Weekly or so (latest Dec 20: MERS, China) | WHO terms are non-commercial (CC BY-NC-SA), so show titles and links only | Pandemics | no |

**Failed or not verified:**
- **Open-Meteo air quality:** free only for non-commercial use, so it's out for a paid Plus.
- **EIA with the demo key:** rate-limited (429); a free key is needed.
- **Not found:** NOAA Coral Reef Watch station files, an LROC (Moon) RSS feed and the JWST weekly schedule all returned 404 at the paths tried.
- **Fusion:** no public shot log exists.
- **Not real:** CDC FluView through Delphi gave no current weeks.

**Coverage:**
- 8 of 32 goals get a visual live window that changes daily: Mars, Life beyond Earth, Earthquake, Carbon removal, Clean air, Grid storage, Small modular reactors, Clean orbits.
- 10 health goals get "new trials this week".
- 7 frontier goals get "new preprints".
- That's 25 of 32 with something new every day or week.
- 7 have nothing that passes today:
  - Feed 10 billion, Clean water and Coral reefs: no verified feed;
  - Moon base and Space solar power: no verified feed;
  - Planetary defense and Reusable rockets: only asteroid passes or launches, which the owner rejected.

## Interactive widgets that pass both tests (ranked)

Both tests: real, new and not already on Parallax; and "so what?".

| Rank | Widget | The interaction is the content | Why it passes | Cost |
|---|---|---|---|---|
| 1 | **Mars today** | Swipe through today's rover photos; tap one for the sol, camera and time taken | New photos most days, nowhere on Parallax yet, and you see the other planet as it is today. Mars and Life beyond Earth | $0 |
| 2 | **Your grid now** | Drag across the next 48 hours to find your region's cleanest hour, and see the nuclear and wind share | Personal, and you can act on it (run the washing machine then). UK through Carbon Intensity; US through EIA with a free key. Grid storage and SMRs | $0 |
| 3 | **CO2 today** | Scrub the Mauna Loa line from 1974 to yesterday, and compare any year with today | The one number Carbon removal fights, updated daily, and not on the site | $0 |
| 4 | **Quakes near you** | Drag the radius (100–1,000 km) and see the last day's quakes around you, sized by magnitude | Live and personal, and it shows what early warning has to catch. Not a copy of any tab | $0 |
| 5 | **Your air** | Pick your city and see PM2.5 now against the WHO guideline, scrubbing through the last 24 hours | Personal, every hour. Needs a free OpenAQ key, and coverage varies by city | $0 (free key) |
| 6 | **Back the problem**, as a flip card (merges the Manager's "Unblock it") | Front: the blocked problem. Flip: the blocker, the latest move and the verified orgs working on it, with Donate | It combines three pieces only Parallax has. Merged so it's one widget, not two | $0 |
| 7 | **What would $X unlock** (upgrades "Cheapest next step") | Drag $1M to $1B and the card fills with the sourced next steps on your goals that the amount covers, cheapest first | The goal page has a static "where a little money goes far" list for one goal; this works across your goals, and dragging is the answer. Upgrading the kept widget avoids a duplicate | $0 |

**Dropped after vetting:**
- **Mini globe and mini timeline:** the owner said no.
- **Asteroid passes and launches:** rejected before.
- **Preprint counts as a widget:** "so what?" is weak; they work as feed items, not as a widget.
- **New objects in orbit:** a number with no action behind it.

## B. Make your call

- **What we have:** `prediction_questions` has 48 open questions. 24 are on live goals (7 goals) and 24 on retired goals, so those need cleaning up. All are yes/no ("will this trial read out", "will this promise be kept"). `predictions` (user_id, key, choice) holds 1 call ever made, "yes".
- **What a slider needs:** a numeric question (for example, "the year of the first crewed Mars landing"). Our data has no such questions: they would come from dated promises, with the promise year as the reference line. That means:
  - a numeric `choice`;
  - an aggregate view that shows the histogram only once at least about 10 members have called (privacy and cold start);
  - resolution through the existing promise verdicts or trial results.
- **Verdict:** it passes "so what?", because it's your own stake. But it's medium work, and at today's member count the histogram stays empty for a long time. Ship the yes/no version on live goals first; it already resolves through push `res:` alerts.
