# Clean orbits Reel v1: "One centimetre" (script, step 1)

Written Jan 2, 2027 (UTC+1) by "Reel: Clean orbits". Goal: `clean-orbits` (id 36, @CleanOrbits), "Orbits cleared of dangerous space debris". Built on the Mars pipeline (`mars.py` / `mars.mjs` / `mars_post.py`, `audio.py`): Blender Cycles on CPU, Kokoro am_michael at 1.12, pop captions, original pad, the live goal card. The scene is `tools/social-render/orbits.py`.

**Nothing is fully rendered or posted.** The full render waits for QA's GO on this script and the Manager's OK on the stills.

## The story in one line

A threat you can't see (one centimetre is enough), how many there are, the proof it already happened (2009), the cascade (it grows by itself), the fight back (a chaser closes on a tumbling dead stage) and a flat, true last line: no real debris has been captured yet. Then the real card: 0 of 19.

## Beats (about 31 s: 28.8 s of 3D, then a 2.6 s goal card)

Line lengths are measured Kokoro am_michael lengths at speed 1.12.

| # | Time (s) | Job | Narration (captions in digits) | Scene and camera |
|---|---|---|---|---|
| 1 | 0.3–4.1 | **Hook** | "A fragment 1 centimetre wide can cause catastrophic damage." | Already moving: a generic satellite glides over Earth's night side (Black Marble city lights), the dawn line ahead; the rising sun rims its edges. On "catastrophic" a small fragment streaks past the camera, motion-blurred. |
| 2 | 4.5–7.7 | **Stakes: how many** | "ESA estimates over 1.2 million are up there." | The camera pulls back: glinting fragments everywhere around the satellite. |
| 3 | 8.2–13.3 | **Proof: it already happened** | "In 2009, two satellites collided at 11.7 kilometres a second." | Two generic satellites on crossing paths. Impact on "collided": a white flash, then a cloud of fragments. |
| 4 | 13.6–16.5 | **The damage** | "More than 2,300 trackable fragments." | The cloud spreads and stretches along the orbit. |
| 5 | 17.0–20.7 | **Turning point: the cascade** | "Even without new launches, ESA says debris would keep growing." | One long pull-back: Earth wrapped in a thickening shell of fragments. |
| – | 20.7–21.5 | Breath | (silence) | The camera turns toward one bright object in the shell. |
| 6 | 21.5–25.8 | **The fight back** | "Nets and harpoons have been tried in orbit, only on targets they brought along." | A generic chaser craft closes on a tumbling dead rocket stage over the day side, holding off, thrusters pulsing. |
| 7 | 26.2–28.2 | **Last line (a statement)** | "No real debris has been captured yet." | The chaser holds, the stage keeps tumbling. No capture is shown. |
| 8 | 28.8–31.4 | **Goal card** | (none) | The last frame holds and darkens under the card. |

"Animation · not to scale" shows beside the corner logo for the whole 3D part (sizes, density and the shell especially).

## Sources, line by line

| Line | Source | Exact wording |
|---|---|---|
| "A fragment 1 centimetre wide can cause catastrophic damage." | ESA, "ESA Space Environment Report 2025", Apr 1, 2025, https://www.esa.int/Space_Safety/Space_Debris/ESA_Space_Environment_Report_2025 | "space debris objects larger than 1 cm in size – large enough to be capable of causing catastrophic damage" |
| "ESA estimates over 1.2 million are up there." | Same ESA page (data to end of 2024) | "...is estimated to be over 1.2 million, with over 50.000 objects of those larger than 10 cm" |
| "In 2009, two satellites collided at 11.7 kilometres a second." | ESA, "About space debris", https://www.esa.int/Space_Safety/Space_Debris/About_space_debris | "The first-ever accidental in-orbit collision between two satellites" ... "occurred at 16:56 UTC, 10 February 2009, at 776 km altitude above Siberia" ... "collided at 11.7 km/s" |
| "More than 2,300 trackable fragments." | Same ESA page | "Both were destroyed, and more than 2300 trackable fragments were generated" |
| "Even without new launches, ESA says debris would keep growing." | ESA Space Environment Report 2025 page | "Even without any additional launches, the number of space debris would keep growing, because fragmentation events add new debris objects faster than debris can naturally re-enter the atmosphere." |
| "Nets and harpoons have been tried in orbit, only on targets they brought along." | DB `nodes` clean-orbits `b2.2` blocker | "Nets and harpoons have been tried in orbit only on targets the test craft carried and released itself, not on real debris." |
| "No real debris has been captured yet." | DB `b2.2` blocker (above, "not on real debris"); `b2.1` blocker: "no one has yet docked with a genuinely tumbling object"; `b2.3` blocker: "No captured piece of debris has yet been deorbited" | – |

The chaser approaching a dead rocket stage is grounded in `b2.1`: "Spacecraft have approached a dead, non-cooperative rocket stage for close inspection". The craft and the stage are generic shapes, no logos, not any real vehicle.

Not used: ClearSpace-1 (its plans have changed; a "may" line needs a current primary source), any cost, the "97% of mass" post (#447, a 2013 study).

## The goal card (read live right before assembly)

    GOAL
    ORBITS CLEARED OF DANGEROUS SPACE DEBRIS
    0 of 19 problems solved · as of Jan 2027
    Latest: ground telescopes read a lost probe's spin (2026)
    Tracked on Parallax · @parallaxprogress

- Numbers (read-only query, Jan 2, 2027, UTC+1): 19 problems (nodes with a parent), 0 solved. Re-read before assembly.
- The milestone is the goal's latest `advance` post, #445: "Ground telescopes used to estimate a lost lunar probe's orientation and spin" (Lunar Trailblazer; Robinson et al., Earth and Space Science, 2026). It is not a solved problem (`b1.4` is `in_progress`).

## Textures (NASA, public domain; nothing committed)

- Earth by day: NASA SVS 3615 Blue Marble, `flat_earth_Largest_still-0330.jpg`, 8192×4096 (assets.science.nasa.gov). "Blue Marble data is courtesy of Reto Stöckli (NASA/GSFC)."
- Earth at night: NASA Earth Observatory Black Marble 2016, `BlackMarble_2016_3km.jpg` (13500×6750), resized to 8192×4096.
- Stars: NASA SVS 4851 Deep Star Maps 2020, `starmap_2020_4k.exr`.
- Satellites, chaser, rocket stage, fragments: procedural in `orbits.py`; generic, no logos.

## What's honest and what isn't (for QA)

- **Not to scale:** the satellites are hugely oversized next to Earth, and the fragments are drawn large and bright so they can be seen at all. Real 1 cm fragments are invisible at these distances. The orbit height (776 km) is to scale.
- **Density is exaggerated** on screen; the shell is a picture of the idea, not a map of real debris.
- **The 2009 satellites are generic**, not Iridium 33 or Kosmos 2251.
- **The capture scene shows an approach only**, no capture, matching the DB.
