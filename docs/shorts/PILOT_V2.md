# Pilot, second version: our own imagery mixed with agency footage (plan, Dec 9)

Owner's direction (Dec 9, answering questions after the first pilot):
- Our own footage is a mix of all kinds: graphics, additions to agency shots, 3D scenes from real data, AI motion. The Moon base reel is the example of the skills to use, not a look to copy.
- How much is our own depends on the video's purpose; across the pool, more of our own than agency footage.
- Redo the six pilot videos with the new mix. Where story and the usage cap conflict, story and relevance win.

This replaces Dec 8 decision 2 ("agency footage is the default") in `SCALE_PLAN.md`.

## Made-shot recipes (reusable for every goal)

Each recipe is a script that renders a shot from data on GitHub's free machines, then goes through the same gates and the same final lens pass (grain, glare, black floor) as agency footage, so the two match.

| Recipe | What it makes | Built from |
|---|---|---|
| R1 Graphics | study clipping, counter, timeline, chart, highlighted sentence; thin type over moving footage, never over black | the goal's own sources (`posts.sources`), Crossref for dates and titles |
| R2 Data globe | the Moon or Earth from space, turning, with true lighting; data laid on it (heat-stress maps, a spacecraft's path) | NASA CGI Moon Kit, LOLA; NASA GIBS; NOAA Coral Reef Watch; JPL ephemeris; published trajectories |
| R3 Data terrain | a camera travelling over real ground with the Sun where it really was | LOLA polar elevation; LROC; JPL ephemeris (from `tools/shorts-lab`) |
| R4 Additions | labels pinned to real places, lamps, a spacecraft drawn where it was | `tools/shorts-lab/explain.py` and the reel's methods, kept small |
| R5 AI motion | an agency rendering or photo given motion | open models through the free Hugging Face allowance; needs the `HF_TOKEN` secret |

## The six videos

| Video | Story | Our own shots | Agency shots |
|---|---|---|---|
| Coral 1 | Heat has hit 84% of reefs since 2023; bred corals and rock piles show they can come back | R2 Earth with NOAA's 2023–25 heat-stress data (opening); R1 counter 84%; R1 clipping of the breeding study (Nature Communications 2024); R2 zoom to Komodo from satellite imagery, then R1 chart 0% → 45% coral cover | NOAA bleached and healthy reef, NASA OCEANOS reef |
| Moon 2 | No one since 1972; forecasts missed; Artemis II flew four people round the Moon | R2 the Moon turning with Earth beyond (opening); R1 timeline 1972 · 2009 promise · 2010 cancelled · 2026; R2 Artemis II's path round the Moon | launch footage, the crew's Earth-set clip |
| Moon 3 | Ice in craters nobody has measured; a lab pulled water from fake icy soil | R3 flight over the south pole with the true Sun, the shadowed craters faintly lit by scattered light and Earthshine (never pitch black), named places pinned (R4); R1 clipping of the 2026 ice study and the LUWEX result; R1 timeline VIPER cancelled 2024 → planned 2027 | NASA's VIPER concept |
| Moon 4 | Soil could shield a base; nobody has moved that much; NASA's diggers | R3 polar ground (opening); R1 clipping of the NASA/USRA soil-throwing study; R1 graphic: metres of soil over a habitat | RASSOR and IPEx tests |
| Moon 5 | NASA's plan step by step | R3 the south-pole site the plan names, true light; R1 timeline robots → landers → crews; R2 approach to the pole from orbit | landers and rovers in test, NASA concept shots |
| Moon 6 | Forecasts that missed (1990, 2005, 2013) | R1 timeline as the spine, each forecast as a clipping of the real paper; R2 the Moon through its phases (time passing) | VIPER in a NASA test chamber |

Own share: about 50–70% of each video's running time.

## Build order and cost

1. R1 graphics, inside `shots.py` as an overlay layer (deterministic, cheap; no render farm needed).
2. R2 and R3 from the lab's Blender scripts as recipes the plan can call; rendered in chunks on the free runners (the lab measured about 15 minutes for a 120-frame shot across 20 machines).
3. R4 labels from `explain.py`.
4. R5 only once `HF_TOKEN` is added by the owner in GitHub (Settings → Secrets → Actions).

Then the six plans, the gates, one render each, and the sheets to the owner.
