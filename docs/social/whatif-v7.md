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
| 2.6 | In 2024, one briefly had a 2–3% chance of hitting us in 2032. | Earth grows, with its terminator and city lights | `posts` #410 (2024 YR4) |
| 8.3 | Then it was ruled out. | The asteroid sails past Earth: a miss | `posts` #410 |
| 9.6 | But could we push one away? | The camera swoops out to the Didymos system | (a question) |
| 11.0 | In 2022, NASA tried. | DART flies in; the camera chases it | `posts` #428, promise #167 |
| 13.1 | It crashed a spacecraft into a small asteroid moon. On purpose. | The chase to impact at 16.5 s: a flash and ejecta | `posts` #428 ("struck Dimorphos, the small moon of Didymos, on 26 September 2022") |
| 17.2 | And the hit shortened its orbit. | The pull-back: Dimorphos's orbit lights up and tightens | `posts` #428 ("The impact shortened Dimorphos's orbit around Didymos") |

**Caption:** "Could we stop an asteroid? In 2024, asteroid 2024 YR4 briefly had a 2–3% chance of hitting Earth in 2032, before refined calculations ruled it out. On 26 September 2022, NASA crashed its DART spacecraft into Dimorphos, a small moon of the asteroid Didymos, on purpose, and the impact shortened its orbit. Animation, not to scale: the distances, sizes and the orbit change are exaggerated. Sources: NASA; PNAS, 2023. Textures: NASA Blue Marble and Black Marble."

## What's honest and what isn't (for QA)

- **Labelled an animation on screen and in the caption.** Earth and Didymos sit close together only for the camera's sake, and the on-screen shrink of the orbit is exaggerated.
- **DART is simplified but recognisable:** a box body, two long roll-out arrays (ROSA) on booms, a high-gain dish, the DRACO camera. It is not an exact model.
- **The asteroids are procedural.** Dimorphos's real shape and boulders are in DART's own images (v3–v5), not here.

## The gap against astry.studios

- Their Reel is artist-made: hand-animated camera moves, detailed models, volumetric plasma and particle effects.
- Ours is procedural geometry with code-keyed camera moves, and a flash plus thrown rocks in place of a simulated ejecta plume.
- It reads as a clean science animation, not at their level.
- Render time limits samples and effects: roughly 2–3 hours per 20 s on this machine.
