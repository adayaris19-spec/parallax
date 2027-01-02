# v8 "Could we stop an asteroid?": beat sheet (for the Manager, before rendering)

The owner on v7: the rendering and the type are strong. The story needs build-up and a payoff, not a cliffhanger. v8 keeps the Blender look and re-uses the rendered 0–11 s (Earth section). Everything after that is new camera work.

All narration times are measured from the voice (Kokoro am_michael, speed 1.12). Total length is about 31 s, including the 2.2 s status card.

| # | Beat | Time (s) | Narration | On screen | Source |
|---|---|---|---|---|---|
| 1 | Hook | 0.3–2.4 | What if an asteroid was headed for Earth? | The rock flies toward Earth (re-used) | (a question) |
| 2 | Stakes | 2.5–8.7 | In 2025, an asteroid briefly had about a 3% chance of hitting us in 2032. | Earth grows, the night side with city lights (re-used) | NASA Planetary Defense blog, 24 Feb 2025 |
| 3 | Relief | 8.8–11.6 | Then new data ruled out any real threat to Earth. | The rock sails past: a miss (re-used up to 11 s) | same |
| 4 | Turn | 11.9–14.9 | But what if one didn't miss? So NASA ran a test. | The swoop out to Didymos and Dimorphos, then DART appears (new) | `posts` #428 |
| 5 | Tension | 15.1–17.4 | A spacecraft, at about six kilometres a second… | The low chase behind DART, the moon growing. The sound rises. Small on-screen "6.1 km/s". No countdown: we have no sourced timing for one | NASA Science, Didymos page (a source on #428): "a speed of about 3.8 miles (6.1 kilometers) per second" |
| 6 | Impact | 18.5 | (none) | A flash and ejecta, then a 0.4 s silence before the boom (new) | #428: 26 Sept 2022 |
| 7 | Question | 19.8–20.6 | Did it work? | The dust thins and the camera rises over the pair (new) | (a question) |
| 8 | Reveal | 20.9–23.4 | Its orbit got shorter by 33 minutes. | A top-down view of the orbit: the ring lights and tightens. On screen: "−33 MIN" (new) | NASA page: "shortened Dimorphos' orbital period around Didymos by 33 minutes" |
| 9 | Contrast | 23.5–25.7 | Success needed just 73 seconds. | "NEEDED: 73 S" appears beside it (2D) | NASA page: "success as shortening Dimorphos' orbital period by at least 73 seconds" |
| 10 | Payoff | 26.0–29.0 | The first time humans purposely changed the motion of a celestial object. | A slow pull back to the whole system, settling (new) | NASA page: "the first time humanity had purposely changed the motion of a celestial object" |
| 11 | Status card | 29.2–31.4 | (none) | "GOAL" / "EARTH PROTECTED FROM ASTEROID IMPACTS" / "1 of 22 problems solved · as of Jan 2027" / "DART test flown: 2022" / "Tracked on Parallax · @parallaxprogress". Numbers re-read live before the render | `goals` and `nodes`, goal 28; #428 |

Rules kept:
- The numbers on screen are only NASA's own (6.1 km/s, 33 min, 73 s). No computed ratios: NASA's "more than 25 times" isn't used, and neither is any percentage of the 12-hour orbit.
- "Animation · not to scale" stays on screen. The orbit tightening is drawn larger than the real change.
- "purposely" stays in the payoff line, as NASA words it.

Render: frames 0–11 s are re-used. About 20 s of new 3D (about 480 frames) takes about 1.5–2 h on 4 cores. The new parts are the camera path, a top-down orbit shot, and the silence and boom in the sound.

## Render (done)

- Rendered 1 Jan 2027, re-voiced after QA (beats 4 and 5). 32.8 s, 1080×1920, 24 fps, integrated loudness −14.9 LUFS. Frame sheet: `reels/whatif-v8-frames.jpg`.
- Frames 1–236 re-use the v7 render (same camera path up to 9.8 s). Frames 237–735 are new. The seam was checked frame by frame.
- Card numbers re-read live before assembly: 1 of 22 problems solved (goal `planetary-defense`), unchanged.
- The MP4 is not in the repo. It goes to R2 under `renders/` once approved.

## Post caption (draft, for QA)

What if an asteroid was headed for Earth?

In Feb 2025, asteroid 2024 YR4 briefly had about a 3% chance of hitting Earth in 2032. New data then ruled out any significant threat. (NASA Planetary Defense blog, 24 Feb 2025)

In 2022, NASA's DART spacecraft hit Dimorphos, a small moon of the asteroid Didymos, at about 6.1 km/s. It shortened Dimorphos' orbit around Didymos by 33 minutes. Success needed just 73 seconds. It was the first time humanity purposely changed the motion of a celestial object. (NASA Science, "Didymos & Dimorphos"; PNAS 2023)

Goal: Earth protected from asteroid impacts. 1 of 22 problems solved, as of Jan 2027. Tracked on Parallax.

Animation, not to scale. Earth: NASA Blue Marble and Black Marble. Stars: NASA SVS Deep Star Maps 2020. Didymos and Dimorphos shapes: NASA/Johns Hopkins APL DART team shape models (NASA PDS Small Bodies Node).

## Final look pass (2 Jan 2027, test stills)

Only the look changes. Story, voice, captions, timing and card are as QA approved.

- **Didymos and Dimorphos:** the DART team's SPC shape models from the NASA PDS Small Bodies Node (`dart_shapemodel` v1.0: `didymos_g_4657mm_spc_obj` v003 and `dimorphos_g_0972mm_spc_obj` v004), scaled to the scene's sizes (not to scale). Boulders are scattered over them.
- **Impact:** a volumetric dust plume and instanced rock ejecta replace the white chunks. The plume trails away as a tail in the reveal shots.
- **Earth:** oceans now glint in the low sun (the mask comes from the Blue Marble colours).
- **DART:** crinkled insulation foil, a black blanket band, framed solar arrays and thrusters.
- **Rocks:** darker regolith, craters and grit.
- **Lighting and finish:** a harder key, a soft cool fill on the rocks and DART only, bloom, slight chromatic dispersion, a cool-shadow/warm-highlight grade and a vignette. Denoising uses albedo and normal passes.
- **Render time:** about +40% a frame (+2.6 to +11 s). The whole Reel takes about 4 h, run in chunks under 2 h.
- **Data credits:** NASA Blue Marble and Black Marble, NASA SVS Deep Star Maps 2020, and the NASA/JHUAPL DART shape models via the PDS Small Bodies Node.
