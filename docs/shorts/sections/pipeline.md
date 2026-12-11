# Pipeline: shared code, recipes and workflows

Shared memory for the pipeline chat ("Shorts · Pipeline"). Only that chat edits this file and the shared code. Section chats ask for changes in the "Needs from the pipeline chat" part of their own section file.

## Owned by the pipeline chat

- `tools/shorts/*.py`, `tools/shorts/template.json`, the gates, `.github/workflows/shorts-*.yml`, and the skill `.claude/skills/parallax-shorts/`.
- The recipe hook: a plan names a recipe and its few parameters, and `shots.py` calls `tools/shorts/recipes/<name>.py`.

## Recipes (our own footage)

See `HANDBOOK.md` sections 3 and 4.

| Recipe | What it does | File | Status |
|---|---|---|---|
| Light, `scatter_fill` from `plate_year_max` | Shadowed ground lifted to scattered light plus Earthshine, textured by each pixel's own sunlit look over the whole plate (fixed camera only); never-lit floors get the scattered light alone, faded in from their rims. Option `"clean": "graticule"` removes SVS 4770's burned-in circle and cross lines (normalised fill from the ground around them). Tested on SVS 4770 2deg: black 57–97% → 2–5% | `recipes/light.py` | **ready** |
| Light, `plate_own_shadows` (moving camera), `day_to_night` | | `recipes/light.py` | to build (refused by name until then) |
| Sky | | `recipes/sky.py` | to build |
| Lights on objects | | `recipes/lamps.py` | to build |
| Composite | | `recipes/composite.py` | to build |
| Data on imagery: `dataplate` made plate | NOAA Coral Reef Watch data over NASA imagery on the true curved Earth, moving between two views while the data plays through its real dates. `data`: `crw-baa` (daily alert area from NOAA STAR's daily files every `step_days`, 7 by default: running maximum, each reef coloured from the day it reached each level, reefs shown faintly first; `reef_only` true by default) or `crw-dhw` (daily Degree Heating Weeks from NOAA's ERDDAP for the region, interpolated, transparent at 0 and on land). `plate`: `bluemarble` (GIBS shaded relief and bathymetry) or `hls` (NASA HLS 30 m: per-pixel median of the `max_views` clearest views between the two `views` dates, clouds dropped). Source: `{"kind": "made", "recipe": "dataplate", "data", "plate", "start", "end", "step_days", "view": {"lat", "lon", "height_km"}, "to": {...}, "seconds", "hold", "opacity", "views", "max_views"}`; the date ticker graphic follows the plate's dates. Tested: Florida Keys DHW Jun 2023 → Feb 2024 on HLS (95 → 85 km tall, 6 clear views Jan–Mar 2024); reef alerts Jan 2023 → Sep 2025 over the Coral Sea on Blue Marble. Build time on this machine: 2–5 min a plate (downloads included) | `recipes/dataplate.py` | **ready** |
| Data on imagery: `reefheat` (annual composites) | the first version, kept: `"recipe": "reefheat"` or `"data": "crw-baa-annual"` | `recipes/reefheat.py` | ready |
| Graphics | `clipping` (quote, cite; or venue, title, authors, text, mark), `counter` (from, to, unit), `chart` (line: x, v; `"type": "bars"`: items, unit), `timeline` (dated points, or plain steps shown as a vertical list), `timeline` `"mode": "ticker"` (a date running through the shot; on a `reefheat` plate it follows the plate's own dates). Both forms work: a shot's `{"name": "graphics", "use": key}` with the plan's top-level `graphics`, or the item written in the shot | `recipes/graphics.py` | **ready** |

**Recipe gates:** `pregate.py` measures each shot after its source recipes (so a lifted plate is judged as it will look); `recipes/gate.py` runs after `shots.py` (black after the change; added light jumping more than 35% in a quarter second); a reef shows only from its CRW date, so nothing appears before its cause.

**Worked examples** (full plans that pass every pre-render gate, made while building the recipes; for the Space and Earth chats to borrow from, not to render): `tools/shorts/recipes/examples/`.
- Moon base 3: s1, s2, s4 on SVS 4770 with `light` + `clean`; three clippings and a timeline. NASA's polar flyin and horizon renders still fail black (moving camera: needs `plate_own_shadows`); the rover update's ice-in-soil animation (146–149 s), VIPER hardware (105–108 s) and VIPER concept (136.6 s, 18% black sky, owner decision) were used instead.
- Coral 1: `reefheat` over Australia's reefs (lat −15, lon 144→147, 4,200 km tall) with a date ticker. Measured from CRW's own annual data with its reef mask: 80% of reef pixels reached Alert Level 1+ in 2023–25 (NOAA's published figure, ~84.4% of reef area, uses its own area weighting: say NOAA's figure, never ours).

**Answers to the sections:** graticule: cleaned in `light` (no gate exception). Plan hook: `recipes` list with `name` or `kind`; top-level `graphics` with `use`. A made plate is a *source* of kind `made` with an `in`/`out` like footage.

A section chat may write a new recipe file itself when nothing here fits. It adds a row with its section's name and tells the pipeline chat in its section file.

## Workflows

- **Render:** `shorts-render.yml`, one video per job, up to 20 at once, free.
- **Save:** `shorts-save.yml`, **ready** (not yet run: needs a first approved video). After the owner says a video is good, its chat adds it to `tools/shorts/save.json` and pushes:
  `{"videos": [{"run": <render run id>, "id": "<plan id>", "name": "short-<goal>-<nn>-<slug>", "approved": "<date, time UTC+1>"}]}`
  - The job takes the `video-<id>` artifact from that run, checks it is at most 40 MB, makes a poster frame, and uploads both to R2 (`renders/<name>.mp4`, `renders/<name>.jpg`) through the reels function's upload route with the `RENDER_TOKEN` repository secret. The run's summary lists the R2 addresses.
  - Without `RENDER_TOKEN` it stops and says so; the owner adds the secret in GitHub. Never ask for its value.
  - Render artifacts expire after 14 days, so save soon after approval. Nothing goes live in the Watch tab from here.

## Changes made (newest first)

- Dec 10–11: **continuous videos (plan format 3)**: `take.py` renders one take of legs joined by dissolves inside camera moves; speed ramps inside a leg (time keys, time-lapse frames average the frames they cover); light on moving cameras (`plate_own_shadows`) and lights by source time; `dataplate` journeys from orbit to the reef (Blue Marble, then HLS at 450–1800 px/degree, tone from Blue Marble, HLS only over land and shallow water at mid-height, a deep-sea floor, never mirrored past its edges); pregate renders the take and measures it through make_video's own picture chain; hard-cut checks in pregate and postgate (looser inside a time-lapse); `accept` covers flat as well as black; render job limit 240 min, runner pinned to Ubuntu 24.04, footage cache saved even on failure. Both first videos passed: coral 1 v3.2 (run 48681140321; postgate flat 45% on open ocean, accepted by the Manager) and Moon base 3 v3 (run 48690097670; never-lit crater floor flat, owner decision flagged).

- Dec 10: **pregate now measures black, flat and brightness on every frame of each shot, after our recipes and after the template's grade (grain included), per full 1080x1920 frame exactly as postgate does.** The fail names the time of the blackest frame. It takes longer: about 7 minutes for an 8-shot video on this machine (was 2). `light` gained a `floor` (0.06 of full scale by default) so lifted shadows stay above the black limit after the grade; with it, Moon base 3's lifted shots s1, s2, s4, s5 pass (they were 16–30% black after the grade). Re-check of Moon base 3's current plan: s7 (VIPER hardware, 105.25 s, no recipe) is 16% black after the grade at +2.71 s and fails; s8 is the known owner decision (26%).

- Dec 10: fixed the KeyError in `pregate.py` on `{"name": "graphics", "use": key}` (reported by Earth): pregate now passes the plan's top-level `graphics` to the recipes, and a missing key is named in a clear error before render.

- Dec 10: `dataplate` (daily CRW alerts and DHW; Blue Marble or a cloud-free HLS composite).

- Dec 9, evening: save workflow (`shorts-save.yml`, `tools/shorts/save.json`).
- Dec 9, evening: recipe layer (`tools/shorts/recipes/`), light (fixed-camera plates), reefheat, graphics, recipe gates; pregate measures after recipes; `h5py` added for NOAA's netCDF files.

