# Fusion "what if" Reel, v1: "Could we build a star on Earth?" (beat sheet, step 1)

Written Jan 1, 2027 (UTC+1) by Parallax · Social · Reel: Fusion. **Step 1 only:** the beats, the lines with their sources, the camera, the assets and three low-sample stills. There is no full render. It waits for the owner's go on the story template (the asteroid Reel, v8).

- **Pipeline:** the v7 one (`docs/social/whatif-v7.md`): Blender 5.3.1 `bpy`, Cycles on CPU, 1080×1920 at 24 fps, one continuous camera. The assembly will be a `whatif.mjs`-style script with Kokoro am_michael at speed 1.12, 1–3-word pop captions at mid-screen, "Animation · not to scale" beside the corner logo, and an original pad from `audio.py`.
- **Scene script:** `tools/social-render/fusion.py`. Today it builds the three sets and the camera for each still; the camera path comes after the go.
- **Stills:** `docs/social/reels/fusion-v1-stills.jpg`. Full resolution, 16 samples, denoised. The captions and the soft bloom on that sheet are mock-ups of the assembly pass; they're in a stand-in font (the Reel uses Geist).

## The story in one line

Hook: a star. Stakes: the Sun needs 15 million degrees to fuse. Build-up: we hold the fire in magnets, and they keep getting stronger. Doubt: no experiment had ever got more energy from fusion than the energy used to drive it (LLNL's wording: target gain, laser energy in). **Turning point:** December 2022, a flash in a laser chamber: 3.15 MJ out from 2.05 MJ in. Payoff: ITER is planned to do it with magnets, and the camera pulls back until the plasma ring looks like the star we started on. The question ("could we build a star?") gets an answer ("we've lit one") and the next problem ("keeping it burning"). It doesn't end on a cliffhanger.

## Beats, final (QA GO on Jan 1, with its fixes; scene 31.4 s + the 2.2 s v8 card = 33.6 s)

The narration times are measured from Kokoro am_michael at 1.12. The camera keys in `tools/social-render/fusion_anim.py` are built on them. The scene is longer than the first plan's 27 s because QA's wording for line 4 ("…the laser energy used to drive it") takes 5.7 s.

| # | Time | Narration (captions show digits) | On-screen number (stamp) | Scene and camera | Source |
|---|---|---|---|---|---|
| 1 Hook | 0.30–1.9 | What if we built a star on Earth? | — | Already moving: a low skim over a star's granulated surface. **Still 1** | (a question) |
| 2 Stakes | 2.15–5.2 | The Sun does it at about 15 million degrees. | "15 million °C" / "The Sun's core · NASA" | The camera climbs away until the star is a disc, then flies into its light. A white wash peaks at 5.35 (the set swap) | NASA Science, [Sun facts](https://science.nasa.gov/sun/facts/): "about 27 million degrees Fahrenheit (15 million degrees Celsius) – hot enough to sustain nuclear fusion" |
| 3 Build-up | 5.45–9.2 | We hold it with magnets. Test magnets now top 20 tesla. | "21.7 tesla" / "Record test magnet · 2025" | Inside the plasma ring, flying backward out through the cut-away to the wide view. The field lines light up one by one from 6.0 s. **Still 2** | DB `nodes` b4.1; `posts` #16 (21.7 T, IEEE TASC 2025) |
| 4 Doubt | 9.45–15.1 | But no experiment had ever got more energy from fusion than the laser energy used to drive it. | — | The camera swings round to the vessel's open end and flies along the ring above the plasma. From 13.6 s the plasma **dims** (a pause, not a crash). A riser, then silence 15.1–15.7 under a black dip (the set swap at 15.65) | LLNL, [Achieves fusion ignition](https://www.llnl.gov/article/49306/lawrence-livermore-national-laboratory-achieves-fusion-ignition): "produced more energy from fusion than the laser energy used to drive it" (wording per QA) |
| 5 Turning point | 15.7–17.5, **flash 17.8**, 18.5–23.9 | Until December 2022. — Lasers put 2.05 megajoules into a target. Out came 3.15. | 19.0–23.9: "3.15 MJ out" / "2.05 MJ laser energy to the target · LLNL, 5 Dec 2022" | Into the laser chamber through its open side, lit dim blue. Beams fire from the wall to the gold target (16.6–17.5). **Flash at 17.8 (still 3)**, 0.4 s of silence, then the hit. The glow cools to orange as the camera arcs round it | LLNL article: "delivering 2.05 megajoules (MJ) of energy to the target, resulting in 3.15 MJ of fusion energy output" |
| 6 Payoff | 24.25–27.8, 28.1–31.0 | ITER, in France, is planned to get 10 times more out than in. — We've lit the spark. Keeping it burning is next. | 25.0–28.0: "10× (planned)" / "Fusion power vs heating power · F4E" | A white wash at 24.0 (the set swap). The tokamak steady, then a long pull back and up until it's a small glowing ring in the dark | DB b1.1 ("ITER (aiming for 10)"); Fusion for Energy, [ITER](https://fusionforenergy.europa.eu/iter/): "ITER will generate 10 times more heat than used to start the fusion reaction" (via QA); `posts` #478 (Cadarache); DB b1.2 |
| Card | 31.4–33.6 | — | — | The v8 card: GOAL / FUSION POWER ON THE GRID / 0 of 22 problems solved · as of Jan 2027 / Latest: ITER port-plug assembly machines delivered · Dec 2026 / Tracked on Parallax · @parallaxprogress | live DB read |

"ITER" is spelled "Eater" for Kokoro only (ITER's usual pronunciation); the caption says ITER.

## The first plan (before QA), kept for the record

## Beats (scene 27.0 s + end card 2.5 s = 29.5 s)

Timings assume am_michael at 1.12, about 3.1 words a second, as in v7. Kokoro fixes the exact times; the camera keys follow them.

| # | Time | Narration (captions show the same words, with digits) | Scene and camera | Source |
|---|---|---|---|---|
| 1 Hook | 0.3–2.6 | What if we built a star on Earth? | Already moving at frame 1: a fast, low skim over a star's granulated surface toward the limb, with motion blur. **Still 1.** | (a question) |
| 2 Stakes | 2.8–5.4 | The Sun does it at about 15 million degrees. | The camera climbs and the surface falls away. The star shrinks to a bright disc dead ahead, and the camera flies into its light (a bloom to white at 5.2) | NASA Science, [Sun facts](https://science.nasa.gov/sun/facts/): "The temperature in the Sun's core is about 27 million degrees Fahrenheit (15 million degrees Celsius) – hot enough to sustain nuclear fusion." Caption: "15 MILLION °C" |
| 3 Build-up | 5.7–9.0 | We hold it with magnets. We've built them above 20 tesla. | The white resolves: we're **inside a glowing ring of plasma**, flying backward out of it. The star has become the plasma. Pulling back through a cut-away tokamak, D-shaped coils sweep past close, and on "magnets" the helical field lines light up one by one in the accent colour. Caption: "20 TESLA". **Still 2** (end of the beat) | DB `nodes` b4.1 (fusion, goal 3): "Magnets above 20 tesla … have been built and tested, including 21.7 tesla in China and 20 tesla in the US"; `posts` #16 (21.7 T, JingTian magnet, IEEE TASC 2025) |
| 4 Doubt | 9.3–13.6 | But no experiment had ever got more energy from fusion than the energy used to drive it. | The camera swings round and dives into the vessel, flying along a field line just above the plasma (the `inside` set). On "more energy", the plasma flickers and dims. A riser, then **silence** 13.6–14.2 as the ring gutters to dark | LLNL, [Achieves fusion ignition](https://www.llnl.gov/article/49306/lawrence-livermore-national-laboratory-achieves-fusion-ignition): "the first controlled fusion experiment in history to reach this milestone … it produced more energy from fusion than the laser energy used to drive it." DB b1.1 adds that no magnetic machine has passed breakeven ("JET's best stayed below it") |
| 5 Turning point | 14.2–20.9 | Until December 2022. *(flash at 15.8)* A laser lab in California got 3.15 megajoules out, from 2.05 of laser energy in. | In the dark, a blue point of light ahead. The camera flies into a laser target chamber; beams fire in from above and below (14.6–15.7) and converge on a small gold cylinder. **Flash and hit at 15.8. Still 3.** Then a slow push through the glow. Captions: "3.15 MJ OUT" / "2.05 MJ IN", with a small fixed line: "Laser energy delivered to the target · LLNL, 5 Dec 2022" | LLNL article: "delivering 2.05 megajoules (MJ) of energy to the target, resulting in 3.15 MJ of fusion energy output"; "NIF — located at LLNL in Livermore, California"; DOE, [Makes history](https://www.energy.gov/articles/doe-national-laboratory-makes-history-achieving-fusion-ignition) |
| 6 Payoff | 20.9–27.0 | ITER, in France, is planned to get ten times more out than in. We've lit one. Keeping it burning is next. | The flash widens to white and resolves into the tokamak from above, bigger and steady, with port plugs along its side. The camera rises and pulls away into the dark until the plasma ring is a small bright ring, **the star again**. Caption "10×", with a small line: "planned · fusion power vs heating power" | DB b1.1: "ITER (aiming for 10) … still being built and haven't run with fuel"; `posts` #478 (F4E: port-plug machines "arrived in Cadarache", 17 Dec 2026); DB b1.2: "Hold a burning plasma steady for hours instead of seconds" (in progress) |
| Card | 27.0–29.5 | — | The last frame holds and darkens under the 2D goal card (below) | live DB read |

**The turning point is at 15.8 s** (58% of the scene), a little before the ⅔ that `video-craft.md` suggests. It leaves the payoff 11 s, which is the build-up the owner asked for ("more build-up and excitement"). If the template from v8 wants it later, beat 2 can take one more line.

**Sound:** the pad in a minor key through beats 1–3, a riser through beat 4, a hard cut to silence at 13.6, a rising charge on the beams, a low hit on the flash at 15.8, and a resolving chord from 20.9.

## End card (2D, read live right before the render)

    GOAL
    FUSION POWER ON THE GRID
    0 of 22 problems solved · as of Jan 2027
    Latest: ITER port-plug assembly machines delivered · Dec 2026
    Tracked on Parallax · @parallaxprogress

- **Numbers:** a read-only SELECT through the Management API on 1 Jan 2027, UTC+1 (the README query for `slug='fusion'`, goal 3): 22 problems, 0 solved (18 in progress, 3 open, 1 blocked: b3.4, enriched lithium-6). Re-read right before the render.
- **Milestone:** `posts` #478 (kind `milestone`, node b4.4). Source: Fusion for Energy, "F4E delivers two more machines to install ITER port plugs", 17 Dec 2026. It is the only `milestone` post for fusion in our DB.
- **Other options for QA:** NIF ignition (Dec 2022) isn't in our DB as a post, so it stays in the narration (primary source, LLNL) and off the card. The record magnet (`posts` #16, 21.7 T) is an `advance`, not a milestone.

## Accuracy notes (for QA)

- **On screen all the time:** "Animation · not to scale".
- **The tokamak is generic, not ITER's design.** It has 18 D-shaped coils (ITER's count, from general knowledge: iter.org refused automated reads, so it isn't verified), a central solenoid, a tiled vessel, port plugs, and about 3 toroidal turns per poloidal turn for the field lines. The stills don't call it ITER; beat 6 does only by narration, over a generic model.
- **The laser chamber is simplified.** NIF fires up to 192 beams ("up to 192 laser beams are fired into a centimeter-sized hollow cylinder called a hohlraum", LLNL LMF page); v1 draws 40. The cylinder is enormously enlarged.
- **Target gain, not plant gain.** Line 4 follows LLNL's wording ("more energy from fusion than the laser energy used to drive it"), and line 5 says "2.05 of laser energy in". The small fixed line in beat 5 ("Laser energy delivered to the target") and the post caption say the same. This is not the energy drawn to run the lasers.
- **"We've built them above 20 tesla"** refers to test magnets (China's 21.7 T and the 20 T CFS/MIT coil), not magnets holding a burning plasma. QA may prefer "Test magnets now top 20 tesla."
- **"We've lit one"** is a metaphor for ignition at NIF. LLNL's pages give no burn duration, so the Reel doesn't claim one. Since then NIF has reached ignition 12 times; the record is 8.6 MJ on 7 Apr 2025, at a target gain of 4.13 (LLNL LMF, [Achieving fusion ignition](https://lmf.llnl.gov/science/achieving-fusion-ignition)). These aren't used. An alternative for line 6b: "And lasers have done it twelve times since."
- **"Ten times more out than in" (ITER)** is a plan ("is planned to"). It's fusion power against heating power (DB b1.1: "aiming for 10"). iter.org couldn't be read from this session (HTTP 403), so the 500 MW from 50 MW figures and ITER's schedule aren't used anywhere.
- **Not used:** ITER's "150 million °C, ten times the Sun's core". It's a common figure, but I couldn't verify it at its source, so beat 2 gives only the Sun's temperature (NASA).
- **The plasma dimming in beat 4** is a mood device, not a real event. If it reads as a claim about disruptions, QA can have it only pause.
- No computed gaps or percentages anywhere. The 3.15 and 2.05 are shown side by side, as LLNL states them, with no gain of our own.

**Post caption (draft):** "Could we build a star on Earth? The Sun fuses atoms at about 15 million °C (NASA). On 5 December 2022, the National Ignition Facility at Lawrence Livermore National Laboratory in California produced 3.15 MJ of fusion energy from 2.05 MJ of laser energy delivered to the target, the first time any experiment got more energy from fusion than the laser energy delivered to the target (LLNL). ITER, being built in France, is planned to generate 10 times more heat than it uses to start the fusion reaction (Fusion for Energy). Animation, not to scale; the tokamak and laser chamber are simplified. Sources: NASA; LLNL; DOE; Fusion for Energy."

## 3D assets (all procedural; nothing downloaded or licensed)

| Asset | How | Status |
|---|---|---|
| Star surface | Sphere; emission from warped Voronoi "distance to edge" (granules and dark lanes) plus noise; limb darkening | In the stills. Option: NASA SDO imagery (public domain) as a texture for more realism |
| Corona / limb glow | A glowing shell | Off in the stills (it showed as a flat band); a bloom pass in the assembly instead |
| Plasma | D-shaped torus: an edge-glow emission shell plus a dimmer core; 12 pink point lights light the vessel | In the stills |
| Field lines | 5 helical curves on the plasma surface, accent colour #8B95FF | In the stills. To do: animate the reveal (bevel factor end) |
| Tokamak | 18 D-shaped field coils, a central solenoid, a tiled vessel and outer wall, port-plug boxes, a cut-away wedge facing the camera | In the stills |
| Laser chamber | A cut-away sphere with portholes; 40 beams in two cones from each end; a gold cylinder; flash sphere and light | In the stills. To do: beams that fire and travel, a flash that animates |
| Inside-the-vessel set | A camera path along a field line | Keyed in `fusion.py` (`--shot inside`), not rendered |
| White transitions (2→3, 5→6) | The camera flies into an emissive bloom; the scene swaps while the frame is white | Planned |

## Render cost (for planning, no money involved)

**The v1 stills took** 29 s (star), 52 s (tokamak) and 122 s (laser chamber) a frame on 4 cores at 16 samples: about 9 hours for the Reel (648 frames). After optimising, the estimate is **about 3.3 hours at 10 samples**.

**What `fusion.py` now does** (all in its "render cost" block):
- **Glowing objects don't light the scene.** The plasma shells, field lines, beams and flash are seen but not sampled as mesh lights, and they cast no shadows. The point lights do the lighting.
- **Only the set in shot is rendered.** The star, tokamak and chamber are far apart, so the other two are hidden.
- **Cheaper sampling.** 3 bounces (space and metal need no more), capped transparency, adaptive sampling and the light tree.
- **Persistent data.** An animation keeps its scene and BVH between frames, so the roughly 10–20 s setup is paid once, not on every frame.
- **`--bench N`** renders N identical frames to time the steady per-frame cost.

**Steady per-frame times** (full 1080×1920, denoised, frames 2–3 of a `--bench 3` run):

| Set | 16 samples | 10 samples | Frames in the Reel |
|---|---|---|---|
| Star (beats 1–2) | 18 s | 15.5 s | about 130 |
| Tokamak (beats 3, 4, 6) | 25 s | 18 s | about 350 |
| Laser chamber (beat 5), beams and flash light on | 62 s | 40 s | about 60 |
| Laser chamber, beams and flash light off | about 35 s | about 20 s | about 100 |

**What the laser tests showed:**
- The beams cost about 13 s a frame and the flash's point light about 12 s. The chamber itself costs almost nothing, and fewer bounces didn't help.
- The flash light is needed for about 1 s and the beams for about 2.5 s. In the animation they're keyed to zero energy or hidden outside that window.

**Totals:**
- At 10 samples: about 2,000 + 6,300 + 2,400 + 2,000 s, about **3.3 h**.
- At 16 samples: about 4.5 h.
- 10 samples looks the same as the v1 16-sample still in a side-by-side crop of the tokamak, so I'd render at 10–12.

## What's weak (honest)

- **Stills 1 and 3 are flatter than astry.studios.** The star's surface reads as a star but has no depth (no spicules or prominences). The laser chamber is a clean diagram: symmetric beams, the flash covers the target.
- **The tokamak is the strongest still,** but it's matte. The bloom and the animated field-line reveal are what should lift it.
- **Untested:** the two white transitions (star → plasma, flash → tokamak). They carry the "one continuous camera" idea, so I'd test them first with a `--preview` path after the go.

## v1 render (Jan 1 2027)

- Full render: 754 frames at 10 samples, about 5 h 32 min on 4 CPU cores (the benchmark said about 3.3 h; frames close to the tokamak ring and in the laser chamber took 35–47 s each with motion blur).
- Card numbers re-read live just before assembly: Fusion power on the grid, 0 of 22 problems solved; latest milestone post #478 (F4E, 17 Dec 2026).
- MP4: 33.6 s, 1080×1920, 24 fps, −14.9 LUFS. Not committed (no MP4s in the repo).
- Frame sheet: `fusion-v1-frames.jpg` (16 frames, time-stamped).
- Fix after the first assembly: the card's "Latest" line ran off the right edge; it now wraps.
- Known look issues, not re-rendered: after the flash (about 19–23 s) the hit light makes the port holes read as pale grey balls and the chamber turns flat grey; the white wash at 5.2 s briefly washes out the "Animation · not to scale" label.
- AI cost: $0 (Kokoro and Blender run locally).

## v1.1 (Jan 2 2027): the laser chamber rebuilt (owner's request)

- The chamber wall is now steel panels with dark recessed seams and a narrow roughness variation. Each port is a dark hole in a raised steel collar with a bright lip (v1's proud dark-glass cylinders read as pale balls). A cool area light from high left (`cfill`) contrasts with the warm glow. The chamber's self-glow is off after the flash, and the centre light is at 8000 W after the flash (was 16000).
- Re-rendered only the laser section: frames 377–576 (15.65–24.0 s), 10 samples, 1 h 19 min. The rest are the v1 frames. The swaps at both ends sit under the black dip and the white wash.
- The "Animation · not to scale" label has a dark backing so it reads under the 5.2 s white wash (assembly only).
- The story, narration, captions, stamps and card are unchanged from QA's GO. The card was re-read live before assembly: 0 of 22, latest milestone #478.
- Frame sheet: `fusion-v1.1-frames.jpg`. Chamber test stills: `fusion-v1.1-chamber-test.jpg`. MP4: 33.6 s, −14.9 LUFS (not committed). AI cost: $0.

## Final (Jan 2 2027): visual pass

- Only the look changed. Story, narration, voice, captions, stamps, timing and facts are as in v1.1 (QA GO).
- Detail pass in `tools/social-render/fusion_detail.py`:
  - **Laser chamber:** the wall is darker and cooler with more contrast. It has worn metal with grime and scratches, a bolted flange (16 hex bolts) on every port, 22 diagnostic snouts with clamp rings and lenses, and 16 cable bundles. Its in-chamber lights are spots, so no light shape shows in frame.
  - **Tokamak:** worn coil metal, bevelled coils and plugs, bolts on both faces of the coils, intercoil blocks, and a cool rim light plus a warm bounce light.
  - **Star:** finer granulation, warped-Voronoi sunspots with umbra and penumbra, and limb darkening.
- **Flash:** hotter and blue-white, cooling to orange. The beams brighten into it, so they stay readable at 17.9 s (QA's note).
- **Grade:** applied at assembly to the 3D frames only, before the text layer: bloom, a short horizontal streak at the flash, slight chromatic fringe, colour balance, contrast, vignette and fine grain.
- **Render:** the full 754 frames, 10 samples with OIDN denoising and motion blur, on 4 CPU cores. It ran in six resumable chunks of under 2 h each: 12:35–17:22 UTC, so 13:35–18:22 UTC+1, 4 h 47 min.
- **Card:** re-read live just before assembly: Fusion power on the grid, 0 of 22 problems solved; latest milestone post #478 (F4E port-plug machines).
- **Outputs:**
  - Frame sheet (MP4 frames with the text layer, same 16 timestamps as v1.1): `fusion-final-frames.jpg`.
  - Look test: `fusion-final-test.jpg`.
  - MP4: 33.6 s, 1080×1920, 24 fps, −14.9 LUFS, peak −1.5 dBFS. Not committed (no MP4s in the repo).
- **Data and references:** everything in the scene is procedural; no images or models were downloaded. The visual references are NASA SDO imagery of the Sun (granulation, sunspots, limb darkening), photos of the NIF target chamber at LLNL (ports, diagnostics, wall panels) and the ITER tokamak design. The figures in the captions keep the sources listed above.
- **Cost:** AI cost $0 (Blender and Kokoro run locally). No paid services.
