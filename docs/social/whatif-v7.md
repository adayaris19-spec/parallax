# v7: "What if" 3D Reel: "Could we stop an asteroid?" (19.6 s)

Written Jan 1, 2027. The owner rejected the v6 reveals as "static images slowly zooming in, not Reels". The target is their second reference, astry.studios' "Could We Build A Bridge to Mars?" (535K likes, 37 s): full 3D with one continuous flying camera, an escalating narrated "what if" story, and word-by-word captions at mid-screen. The owner approved a Blender test. Nothing has been posted.

## How it's made

- **Renderer:** Blender 5.3.1 (the free, open-source `bpy` package from pip), headless, with Cycles on CPU.
  - 1080×1920 at 24 fps, 16 samples, OpenImageDenoise, motion blur, AgX.
  - About 13–25 s per frame on 4 cores, so about 2–3 hours for the Reel.
- **Scene:** `tools/social-render/whatif.py`. `--test` renders the 3 s pipeline test; `--preview` renders a quick low-resolution check of the camera path.
- **Assembly:** `tools/social-render/whatif.mjs` adds:
  - Kokoro am_michael narration at speed 1.12;
  - captions of 1–3 words at mid-screen, with key words in the accent colour;
  - "Animation · not to scale" beside the corner logo, and @parallaxprogress in the last second;
  - an original ambient pad from `audio.py`, with a rise and a low hit at the impact.
- **Textures:**
  - Earth by day: NASA Blue Marble Next Generation, 8192×4096, from NASA SVS 3615 ("Blue Marble data is courtesy of Reto Stöckli (NASA/GSFC)").
  - City lights: NASA Black Marble, "City Lights 2012 – Flat map" (images.nasa.gov GSFC_20171208_Archive_e001589, Suomi NPP).
  - Stars: NASA SVS Deep Star Maps 2020 (4851).
  - The asteroids, DART and the ejecta are simple procedural models.

**To render:**

    python3 tools/social-render/whatif.py <tex dir> <frames dir> --samples 16
    KOKORO_DIR=<dir> node tools/social-render/whatif.mjs <frames dir> <out dir>

## The story: narration and sources

| Time | Narration (the captions show the same words, with digits) | On screen | Source |
|---|---|---|---|
| 0.3 | What if an asteroid was headed for Earth? | The camera flies alongside a tumbling asteroid toward Earth, through small rocks | (a question) |
| 2.5 | In 2025, an asteroid briefly had about a 3% chance of hitting us in 2032. | Earth grows, with its terminator and city lights | NASA Planetary Defense blog, 24 Feb 2025 (2024 YR4; NASA's peak estimate 3.1%, ESA 2.8%, in February 2025). QA correction: the year was wrong in `posts` #410 |
| 8.8 | Then new data ruled out any real threat to Earth. | The asteroid sails past Earth: a miss; the camera swoops out to the Didymos system | NASA Planetary Defense blog, 24 Feb 2025 ("no significant threat"; the odds fell to 0.004%, not zero, hence "any real threat" and not "ruled it out") |
| 11.7 | In 2022, NASA crashed a spacecraft into a small asteroid moon. On purpose. | DART flies in; the camera chases it to impact at 16.5 s: a flash and ejecta | `posts` #428 ("struck Dimorphos, the small moon of Didymos, on 26 September 2022"), promise #167 |
| 17.5 | And the hit shortened its orbit. | The pull-back: Dimorphos's orbit lights up and tightens | `posts` #428 ("The impact shortened Dimorphos's orbit around Didymos") |

The line "But could we push one away?" was cut. The corrected lines 2 and 3 are about 2.7 s longer, and the render ends at 19.6 s with the impact fixed at 16.5 s.

**Caption:** "Could we stop an asteroid? In February 2025, asteroid 2024 YR4 briefly had about a 3% chance of hitting Earth in 2032 (NASA's peak estimate: 3.1%), before new observations showed it poses no significant threat to Earth. On 26 September 2022, NASA crashed its DART spacecraft into Dimorphos, a small moon of the asteroid Didymos, on purpose, and the impact shortened its orbit. Animation, not to scale: the distances, sizes and the orbit change are exaggerated. Sources: NASA Planetary Defense, 24 Feb 2025; NASA; PNAS, 2023. Textures: NASA Blue Marble and Black Marble."

## What's honest and what isn't (for QA)

- **Labelled an animation on screen and in the caption.** Earth and Didymos sit close together only for the camera's sake, and the on-screen shrink of the orbit is exaggerated.
- **DART is simplified but recognisable:** a box body, two long roll-out arrays (ROSA) on booms, a high-gain dish, the DRACO camera. It is not an exact model.
- **The asteroids are procedural.** Dimorphos's real shape and boulders are in DART's own images (v3–v5), not here.

## The gap against astry.studios

- Their Reel is artist-made: hand-animated camera moves, detailed models, volumetric plasma and particle effects.
- Ours is procedural geometry with code-keyed camera moves, and a flash plus thrown rocks in place of a simulated ejecta plume.
- It reads as a clean science animation, not at their level.
- Render time limits samples and effects: roughly 2–3 hours per 20 s on this machine.

## v7.1: status end card (2.2 s, 2D overlay only)

"GOAL" / "EARTH PROTECTED FROM ASTEROID IMPACTS" / "1 of 22 problems solved · as of Jan 2027" / "DART test flown: 2022" / "Tracked on Parallax · @parallaxprogress" (QA layout).

- The goal name and "1 of 22" come from a live read of `goals` and `nodes` for `planetary-defense` (goal 28) on 1 Jan 2027, UTC+1. 22 problems are mapped. The one solved problem is "Measure tiny forces like sunlight heating that shift orbits". The rest: 16 in progress, 5 open.
- "DART test: 2022" comes from `posts` #428 (impact on 26 September 2022). DART isn't one of the solved problems: "Predict how much a spacecraft impact changes speed" is still in progress.
- Still: docs/social/reels/whatif-v7.1-endcard.jpg.
