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

## One "Live" widget, pointed at any followed goal (owner and Manager, Dec 28)

This is the best free feed per goal, tested on Dec 28.

The 2-second test asks: would a normal person get it in 2 seconds? The verdicts are:
- **Pass:** the photo, number or list reads on its own.
- **Weak:** it's real, but plain words won't carry it, or it barely changes.
- **None:** there's no good feed. These aren't padded.

| Goal | Best free feed | What the member sees | Changes | 2-second test |
|---|---|---|---|---|
| Humans living on Mars | NASA Mars raw images (Perseverance and Curiosity), filtered to the main cameras (Mastcam-Z, Navcam) | **Photo:** "Mars today, sol 2081, Perseverance" | Most days | Pass |
| Finding life beyond Earth | The same Perseverance feed (it's collecting samples that could hold signs of past life) | **Photo**, with that line | Most days | Pass |
| Healthy coral reefs | NOAA Coral Reef Watch, global bleaching alert map, 7-day maximum (PNG) | **Map:** "Red: reefs under bleaching alert this week" | Daily | Pass (with the one-line legend) |
| Removing CO2 from the air | NOAA Mauna Loa daily CO2 | **Number:** "431.3 ppm yesterday, up from about 428 a year ago" (the exact year-ago value read from the file) | Daily | Pass |
| Clean air in every city | OpenAQ v3 (free key) | **Number:** "PM2.5 in your city: 9 µg/m³, the WHO guideline is 5" | Hourly | Pass (where your city has a station) |
| Earthquake early warning | USGS real-time feed | **List or map:** "3 quakes of M2.5+ near you today; largest M4.2" | Minutes | Pass |
| Fully reusable rockets | Launch Library 2, previous launches (booster landings) | **Number:** "Booster B1095 landed on its 10th flight, Dec 26" | Every few days | Pass. Note: launches were rejected as "today in space"; this is only for members who follow this goal |
| Small modular reactors | UK Carbon Intensity (US: EIA, free key) | **Number:** "Nuclear makes 16% of UK power right now" | 30 minutes | Pass. The owner found the full "Grid now" view confusing; this is one number only |
| Stopping pandemics | WHO Disease Outbreak News (titles and links only, because of WHO's terms) | **List:** "Dec 20: MERS, China" | Weekly or so | Pass |
| A world free of malaria | ClinicalTrials.gov, newly registered | **Number + list:** "3 new malaria trials registered in 2 weeks" (titles are jargon, so lead with the number) | Weekly | Pass (the number) |
| TB, Alzheimer's, Cancer blood test, Slowing aging, Spinal cord repair, Brain implants, Restoring sight, Superbugs (8 goals) | The same ClinicalTrials.gov feed | The same: number first | Weekly | Pass (the number) |
| Grid-scale storage | UK Carbon Intensity | **Number:** "Wind and solar make 67% of UK power right now", but the link to storage needs a sentence | 30 minutes | Weak |
| Orbits cleared of debris | CelesTrak, last 30 days | **Number:** "174 new objects put in orbit in 30 days" | Daily | Weak: real, but nothing to do with it |
| Earth protected from asteroid impacts | JPL Sentry | **Line:** "No known asteroid has a significant chance of hitting Earth; 2,283 are being tracked for any risk" | Rarely | Weak: barely changes (and asteroid passes were rejected) |
| Quantum computing, Room-temperature superconductors, Quantum internet, Humanoid robots, Fusion, Solid-state batteries, Human brain wiring map (7 goals) | arXiv or bioRxiv new preprints, with real dates | **Number:** "4 new papers today", but the titles are jargon | Daily | Weak |
| A permanent human base on the Moon | No live imagery feed found (LROC RSS 404; NASA's image library latest is Oct 2026). Launches are in the Calendar | — | — | **None** |
| Solar power beamed from space | No public live feed | — | — | **None** |
| Feeding 10 billion people | FAO Food Price Index: the public CSV path stops at Mar 2018 | — | — | **None** |
| Clean drinking water for everyone | No live public feed (JMP data is yearly) | — | — | **None** |

**Totals:**
- **Pass: 18 goals.** Mars, Life beyond Earth, Coral, Carbon removal, Clean air, Earthquake, Reusable rockets, SMR, Pandemics, and 9 health goals with "new trials".
- **Weak: 10 goals.**
- **None: 4 goals.**

Several Live widgets can sit side by side, one per followed goal.

## More "Make your call"-style widgets, vetted hard

Each must be stake-based, interactive and fun, and resolve on a real outcome.

**Passes:**
- **Make your call** (kept by the owner): yes or no on a dated trial readout or promise; it resolves through the verdict or the result, with a push alert. *Fix first:* 24 of the 48 open questions sit on retired goals.
- **Which part moves first?** Pick which branch of your goal's map (5–6 per goal) gets the next advance. It resolves the day a post lands, and you see whether you read the map right. At today's volumes (about 5 posts per goal a month) a busy goal resolves within days and a quiet one within weeks. Data: `posts.node_key` mapped to the branch. Why it passes: a real outcome, a fast loop, and it teaches the map without being "Learn". $0.

**Fails:**
- **Higher or lower on a live number:** CO2 always goes up, and quake counts are noise, so it's trivial or a gamble.
- **Call the launch date:** launches were rejected.
- **Guess the cost before the reveal:** the rejected Learn pattern.
- **"What year will it happen?" slider against the Parallax horizon:** it never resolves on a real outcome in a member's time with us.
