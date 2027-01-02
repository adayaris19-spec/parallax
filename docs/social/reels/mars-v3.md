# Mars Reel v3: detail and look (test stills, Jan 2)

Story, narration, captions and timing are unchanged from the QA-approved v1/v2. This pass changes only the visuals.

Stills: `mars-v3-stills.jpg` (v2 left, v3 right, at 12.6, 15.0, 19.5, 21.3, 23.2 and 24.7 s). v3 is graded with `mars_post.py`; v2 is as it shipped.

## What changed

1. **Real Jezero ground (USGS Astrogeology, Mars 2020 landing-site data, free GeoTIFFs; `mars_hirise.py`).**
   - **CTX DTM, 20 m:** the relief seen from the air, inside its 30 km box (MOLA stays outside it). It also feeds a bump map, so the delta's scarps and channels read in the dive and rise. Relief is still ×3.
   - **HiRISE, 25 cm image and 1 m DTM:** 200 m round the landing site. They're used at the rover's scale, not to scale with the globe. The image's brightness pattern modulates the ground colour near the rover. The DTM's real bumps, with the local tilt removed, shape the ground near the rover. The site is flat: ±0.35 m within 25 m, so this is subtle.
2. **Low sun.** About 14° above the horizon in the ground shots, so shadows are long. The sun is keyed back to its v2 height for space and the globe.
   - **Blue glow round the sun:** the sky near the sun turns blue, as Mars's does (NASA PIA19400, Curiosity's sunset).
   - **Ground set turned:** the rover and the ground camera path are turned 157° about the site, so the light comes from the side and behind. The rover's heading was never a claim.
   - **Fill light:** a soft fill stands in for the dusty sky, so shadows aren't black.
3. **Dust in the air.**
   - A thin volume round the rover gives light shafts, only while the camera is low (13.4–22.6 s).
   - About 300 drifting motes in a light wind.
4. **Depth of field** on the rover shots: f/4, focused on what the camera looks at.
5. **Grade and lens, in post (`mars_post.py`):** cool shadows and warm highlights, kept subtle; soft bloom; about 1 px of chromatic aberration at the corners; a light vignette.
6. **Clean-up.**
   - **Viking colour:** its blue-violet basalt is pulled toward grey-brown (`mars_layers.py`, `unblue`). This fixes the patch east of Jezero in the rise.
   - **CTX strips:** brightness steps are flattened. They're softer but still faintly visible from high up.
   - **More rocks:** 420, most of them small and near the rover.
   - **Earth:** hidden after 10.6 s, so it can't show in the Mars sky.

## Not done, for accuracy

- **Wheel dust:** the rover is parked while MOXIE runs.
- **Sample tubes or drill marks:** the first abrasion was Aug 2021 and the first core Sept 2021, neither at the landing site. The tube depot was at Three Forks in Dec 2022.
- **Heat glow on the dive:** the camera is not an entry vehicle.

## For QA

- **QA: GO on all 5 points (Jan 2, 02:26 UTC+1).**
- **Post caption credits (QA's wording):** "HiRISE: NASA/JPL-Caltech/University of Arizona; DTMs: USGS Astrogeology; CTX: NASA/JPL-Caltech/MSSS". The draft caption in `mars-v1.md` is updated.

## Data products used (traceable)

All from USGS Astrogeology's Mars 2020 landing-site data (the TRN products), public, at `https://planetarymaps.usgs.gov/mosaic/mars2020_trn/`. It redirects to `asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/mars2020_trn/`. `mars_hirise.py` reads only the windows named below.

- **HiRISE orthomosaic, 25 cm:** `HiRISE/JEZ_hirise_soc_006_orthoMosaic_25cm_Eqc_latTs0_lon0_first.tif`, a 200 m × 200 m window centred on 18.4447°N, 77.4508°E.
- **HiRISE DTM, 1 m:** `HiRISE/JEZ_hirise_soc_006_DTM_MOLAtopography_DeltaGeoid_1m_Eqc_latTs0_lon0_blend40.tif`, the same 200 m window.
- **CTX DTM, 20 m:** `CTX/JEZ_ctx_B_soc_008_DTM_MOLAtopography_DeltaGeoid_20m_Eqc_latTs0_lon0.tif`, the whole file (77.160–77.699°E, 18.211–18.721°N).
- **Unchanged from v2:** Viking MDIM 2.1, MGS MOLA, and the CTX mosaics via NASA Mars Trek (`mars-v2.md`).
- **Stylised, covered by "Animation · not to scale":** the low sun, the sky glow, the dust, the grade, and HiRISE used at rover scale.

## Golden-hour tweak (Manager, Jan 2)

Stills: `mars-v3-golden.jpg` (v3 test vs golden at 15.0 and 21.3 s, plus golden at 19.5 s).

- **Lower sun:** 8° instead of 14° (`--sunel`).
- **Warmer sun:** (1.0, 0.8, 0.58) in the ground shots, with energy 13 (`--sune`).
- **More contrast:** the sky fill is cut from 1.2 to 0.7.
- **Ground set turned −75° instead of −157° (`--rot`):** the sun now sits ahead of the camera, about 35–40° off-centre. Shadows stretch toward the camera, and the rover is side- and back-lit.
- **Kept:** the blue glow round the sun.
- **Cost:** about the same as the v3 test.

## Render cost (measured on the stills)

- **Per frame:** ground frames take about 44–50 s, against about 25 s in v2. Dive and rise frames are about the same as v2.
- **Full v3:** about 4–4.5 h in 3 chunks, plus about 20 min for the post grade.

## Rock tweak (Manager, Jan 2)

- **At 19.5 s:** a big blurred rock sat mid-frame. Rocks within 0.5 units of the camera's ground path now shrink to as little as 35% of their size. What is left of it sits at the lower edge.
- **Checked before the full render:** the dive end (12.6 and 13.3 s) and the rise (23.2 s), with the −75° turn. Both were clean.

## Full render (Jan 2, v3.0)

- **Frames:** 653, rendered in 2 chunks from 02:40 to 06:36 UTC+1 (about 3 h 56 min). All were checked as readable.
- **Post grade:** `mars_post.py`, about 17 min.
- **MP4:** 29.79 s, 1080×1920, 24 fps, h264 and AAC. It stays out of git.
- **Goal card:** re-queried live from Supabase right before assembly at 06:55 UTC+1: "Humans living on Mars", 0 of 25 solved, the same as v2.
- **QA sheet:** `mars-v3-sheet.jpg` (15 frames, 1.0 s to 28.6 s).
- **Known weak spots:**
  - Faint CTX strip edges show from high up (dive and rise).
  - Slight grain in the low sky, from the dust volume.
  - The rim light on the rover is modest.
