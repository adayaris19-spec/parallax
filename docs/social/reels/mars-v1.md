# Mars "what if" Reel v1: "Could humans survive on Mars?" (beat sheet, step 1)

Written Jan 1, 2027 (UTC+1) by "Parallax · Social · Reel: Mars". This is step 1 only: the story, sources, scene and 3 low-sample stills. **Nothing is fully rendered or posted.** The full render waits for the Manager's go, after the owner approves the story template on the asteroid Reel (v8).

Built on the v7 pipeline (`tools/social-render/whatif.py` + `whatif.mjs`, `docs/social/whatif-v7.md`). The Mars scene is `tools/social-render/mars.py`.

## The story in one line

A question, then three things that could kill you (the trip, the radiation, the air), then the turning point (we have already made oxygen there), and a payoff that closes the loop (scale it up and crews may make the oxygen to breathe *and to fly home*). It answers the hook instead of leaving a cliffhanger. The goal card ends it.

## Beats (29.8 s: 27.2 s of 3D, then a 2.6 s goal card)

**v1.2 (final):** the times below are the real Kokoro am_michael line lengths at speed 1.12, measured before the render. `mars.py`'s camera keys and `mars.mjs`'s `LINES[i].at` use them.

| # | Time (s) | Job | Narration (captions show the same words, 1–3 at a time, digits for numbers) | Scene and camera | Sound |
|---|---|---|---|---|---|
| 1 | 0.3–2.1 | **Hook** | "Could humans survive on Mars?" | Already moving. The camera is just ahead of a crew ship as it leaves Earth. Earth (Blue Marble) is big behind the ship. | A low pad starts |
| 2 | 2.4–4.8 | **Stakes 1: the trip** | "First, six to nine months in deep space." | The camera swings round the sunlit side of the ship until it is behind it. Earth drops away and Mars appears ahead as a small red disc. | A wind-like whoosh as it swings round |
| 3 | 5.1–10.0 | **Stakes 2: radiation** (the stakes rise) | "Galactic cosmic rays pass through ordinary shielding. Adding more barely helps." | Blue-white streaks cut through and past the hull from every side. The camera rises over the hull, so Mars grows past it. | Sharp ticks on each streak; a riser starts |
| 4 | 10.2–14.0 | **Stakes 3: the air** (the worst one) | "And the air on Mars is 96% carbon dioxide." | The camera leaves the ship and dives at Mars: the globe fills the frame, then the ground rushes up over Isidis to Jezero Crater. | The riser peaks |
| – | 14.0–14.6 | **Breath** | (silence) | Through the haze: the black sky turns butterscotch and the camera levels out over the crater floor. | The pad drops to near silence |
| 5 | 14.6–20.0 | **Turning point** | "But in 2021, a device on NASA's Perseverance rover made oxygen from that air." | Low over the floor, the camera pushes in on the rover (NASA's own 3D model). On "made oxygen" a soft blue glow comes up at MOXIE's place in the body, with a small label: "MOXIE (inside the rover)". | A warm hit on "oxygen"; the pad turns to a major chord |
| 6 | 20.3–21.8 | **Turning point, landed** | "A first on another planet." | The camera orbits the rover at wheel height, into the sun. | Held |
| 7 | 22.3–26.6 | **Payoff: the loop closes** | "Scale it up, and crews may make the oxygen to breathe, and to fly home." | One long rise: straight up from the rover, through the sky (it turns back to black), until the whole planet shows. A blue pin lights up on Jezero. | The pad swells and resolves |
| 8 | 27.2–29.8 | **Goal card** (2D) | (none) | The last frame holds and darkens under the card (below). | A soft chime |

"Animation · not to scale" stays beside the corner logo for the whole 3D part, as in v7. @parallaxprogress shows on the card.

### Why this shape (the owner's notes on v7)

- **More build-up:** three escalating problems (beats 2–4) before the turn, each worse than the last, and each leaves a problem open.
- **A clear turning point:** the only beat with a silence before it, a new place (the ground), a new subject (the rover) and a new chord.
- **No cliffhanger:** the payoff answers the hook. Its last words ("to fly home") also close the trip beat 2 opened. The goal card then says plainly where the goal stands.

## Sources, line by line (QA: GO on Jan 1 after one fix, applied in v1.2)

| Line | Source | Exact wording in the source |
|---|---|---|
| "Could humans survive on Mars?" | (a question) | – |
| "six to nine months in deep space" | DB `nodes` mars `b2.1` title | "Shield crews from deep-space radiation on a 6–9 month transit" |
| "Galactic cosmic rays pass through ordinary shielding. Adding more barely helps." | DB `nodes` mars `b2.1` blocker; `posts` #2 headline | "Galactic cosmic rays pass through ordinary shielding like aluminum or polyethylene. Adding more of it barely lowers the dose."; "Extra shielding barely cuts cosmic-ray dose on the trip to Mars" |
| "the air on Mars is 96% carbon dioxide" | NASA news release 21-044, Apr 21, 2021, https://www.nasa.gov/news-release/nasas-perseverance-mars-rover-extracts-first-oxygen-from-red-planet/ | "Mars' atmosphere is 96% carbon dioxide." (NASA's Mars facts page says only "mostly of carbon dioxide, nitrogen, and argon", with no percentage) |
| "in 2021 … made oxygen from that air" | DB `posts` #3; the same NASA release | #3: "It first did this on April 20, 2021"; NASA: "converting some of the Red Planet's thin, carbon dioxide-rich atmosphere into oxygen" |
| "a device on NASA's Perseverance rover" | DB `posts` #3 | "MOXIE, a small device on NASA's Perseverance rover" |
| "A first on another planet." | DB `posts` #3 headline; the NASA release | "MOXIE made oxygen from Martian air, a first on another planet"; "MOXIE isn't just the first instrument to produce oxygen on another world" |
| "Scale it up" (**no number**) | QA, Jan 1: the DB's "a few hundred times" (`b4.1`) doesn't trace to its evidence, so the number is dropped. NASA release 21-044: "a one-ton oxygen converter – a larger, more powerful descendant of MOXIE that could produce those 25 tons" | – |
| "crews may make the oxygen to breathe, and to fly home" | DB `nodes` `b4.1` why; JPL, Sept 6, 2023, https://www.jpl.nasa.gov/news/nasas-oxygen-generating-experiment-moxie-completes-mars-mission/ | "Oxygen is needed for breathing and rocket fuel"; JPL: "a source of rocket propellant, which would be required in industrial quantities to launch rockets with astronauts for their return trip home". It's a plan, so "may" |

Not used on screen, but for the caption and QA: MOXIE made 122 g of oxygen in 16 runs, "about what a small dog breathes in 10 hours" (JPL, Sept 2023). Lifting four astronauts off Mars would need about 25 metric tons of oxygen (NASA release 21-044). No gap or ratio is computed from these.

**Promise #5 is left out on purpose.** The brief listed it ("Elon Musk publicly aimed for SpaceX to fly a human crew to Mars by about 2028"). In our DB its only source is a 2018 University of Cape Town thesis quoting the goal second-hand ("within 10 years"), its status is `pending` and it has 0 independent sources. That's too weak for a spoken claim under the accuracy rule. If QA or the Manager wants it, the safe form is a caption line, "A 2018 paper cites SpaceX's public aim of a crewed Mars flight within 10 years", or a primary SpaceX source added first.

### Draft post caption

"Could humans survive on Mars? The trip takes about 6–9 months, galactic cosmic rays pass through ordinary shielding, and Mars's air is 96% carbon dioxide. But on April 20, 2021, MOXIE, a small device on NASA's Perseverance rover, made oxygen from that air: the first instrument to produce oxygen on another world. Over 16 runs it made 122 grams, about what a small dog breathes in 10 hours. NASA says a one-ton, more powerful descendant of MOXIE could make the 25 tons of oxygen a rocket would need to lift four astronauts off Mars; none has been built yet. Animation, not to scale; relief exaggerated: the ship is a generic shape, not a real vehicle. Sources: NASA, Apr 2021; NASA JPL, Sept 2023. Textures and model: NASA (Viking and MOLA via Mars Trek; CTX: NASA/JPL-Caltech/MSSS; HiRISE: NASA/JPL-Caltech/University of Arizona; DTMs: USGS Astrogeology; Blue Marble; Perseverance 3D model)."

(v2, Jan 1: QA asked for the CTX credit and "relief exaggerated"; both added. v3, Jan 2: HiRISE and DTM credits added in QA's wording; products listed in `mars-v3.md`.)

## The goal card (2D, read live right before the render)

    GOAL
    HUMANS LIVING ON MARS
    0 of 25 problems solved · as of Jan 2027
    MOXIE made oxygen on Mars: Apr 2021
    Tracked on Parallax · @parallaxprogress

- **The numbers today** (read-only query, Jan 1, 2027, UTC+1; it's re-run right before the render): goal 1, slug `mars`, name "Humans living on Mars". 25 problems (nodes with a parent), 0 solved. The query is in `tools/social-render/README.md`.
- **The milestone** comes from `posts` #3 (April 20, 2021). MOXIE isn't a solved problem: `b4.1` "Produce oxygen from Martian air at useful scale" is still `in_progress`, so the card says "made oxygen", not "solved".
- "0 of 25" is the true state, and the card states it flat. The story before it is what gives the 0 its context.
- `tools/social-render/mars.mjs` builds the card: a "GOAL" kicker, the goal name, "N of M problems solved · as of <Mon YYYY>", the milestone, and "Tracked on Parallax · @parallaxprogress". It reads these from `card.json`, written by the live query right before assembly.

## 3D assets (all NASA, public domain)

| Asset | Source | Used for |
|---|---|---|
| Mars colour, 8192×4096 | NASA Mars Trek (trek.nasa.gov) tiles of the **Viking MDIM 2.1 colour mosaic** (USGS/NASA), zoom 4, stitched | The globe; the floor's base colour |
| Mars relief, 4096×2048 | NASA Mars Trek tiles of the **MGS MOLA DEM** (463 m), zoom 3 | A light bump on the globe |
| Perseverance rover | NASA-3D-Resources, `Mars 2020 Perseverance Rover.blend` (its textures are packed in). The `.glb` in the same folder is Draco-compressed, and the pip `bpy` can't read Draco, so the `.blend` is used | Beats 5–7 |
| Earth, 2048×1024 | NASA SVS 3615 Blue Marble (`flat_earth03.jpg`; "Blue Marble data is courtesy of Reto Stöckli (NASA/GSFC)") | Beats 1–2 |
| Stars | NASA SVS 4851 Deep Star Maps 2020 (`starmap_2020_4k.exr`) | Space background |
| Crew ship, cosmic-ray streaks, rocks, the floor's fine detail, the sky | Procedural, made in `mars.py` | The ship is a **generic shape, not any real or planned vehicle** |

None of these files is committed. `mars.py` reads them from a folder (`mars_8k.jpg`, `mola_4k.png`, `earth.jpg`, `rover.blend`, `starmap_2020_4k.exr`). How to fetch and stitch them is in `tools/social-render/README.md`.

## What's honest and what isn't (for QA)

- **Not to scale, on purpose:** Earth and Mars sit close together, the 6–9 month trip is squeezed into 10 s, and the rover is enormous next to the planet.
- **The cosmic rays are a picture of an idea.** The particles can't be seen, and real ones aren't lines of light.
- **The floor is warmer than the Viking mosaic.** The mosaic shows the Jezero region as dark. Near the rover, the floor's colour is pushed toward the tan of Perseverance's own photos, and its fine grain, rocks and ripples are procedural. It's not Jezero's real terrain.
- **MOXIE sits inside the rover's body,** so it can't be seen. The glow marks where it is, and the label says it's inside.
- **The sky** is a simple butterscotch gradient, not a simulated Martian atmosphere.
- **Final pass (Jan 2): a DTM edge artefact was removed, the real relief kept.** In v3 the CTX DTM's heights were blended toward a flat value at the edge of its coverage (about 20 km from the site). In the rise, that drew a false straight band and a square outline round the site; it is gone in the final. The ridge west of the rover at 24.2 s is real: the CTX DTM rises about 550 m between 6 and 10 km west of the site (77.30–77.36°E). It is kept. Evidence: `mars-final-ridge-check.jpg`; details in `mars-final.md`.
- **Also in the final pass:** the CTX mosaic's strip-to-strip brightness steps were levelled (destriping). That changes brightness offsets between image strips only, not landforms.

## Stills (4 samples + OIDN, 1080×1920; v1.1, Jan 1)

`docs/social/reels/mars-v1-stills.jpg` (all three side by side), plus each one on its own:

1. `mars-v1-00_80s.jpg`, **the hook (0.8 s):** the crew ship leaving Earth.
2. `mars-v1-07_20s.jpg`, **stakes 2 (7.2 s):** blue cosmic-ray streaks through the hull, with Mars ahead.
3. `mars-v1-18_50s.jpg`, **the turning point (18.5 s):** Perseverance from its front right, with MOXIE's blue glow on the body's side.

### Fixes after the Manager's review (v1.1)

- **Ray streaks:** a thin blue core (strength 3.5, down from 30) plus a faint transparent halo, so they read as blue light, not white sticks.
- **MOXIE glow:** a blue emissive patch on the body's front right, plus a small light spilling onto the deck. MOXIE is inside the body there: the rover faces −Y in NASA's model, so its right side is −X. The camera's orbit now comes round to that side (beats 5–6).
- **Ship:** a docking ring, four habitat rings, radiator fins, RCS pods, an antenna dish, and faint panel lines on the hull. It's still a generic shape.
- **Floor:** levelled under the rover, so no wheel floats.

### Render time: now about 2.5 h for the full 26 s (it was 6–8 h)

Measured per frame on 4 cores, in animation mode:

| Part | Frames | s/frame | Total |
|---|---|---|---|
| Space, 0–10 s | 240 | ~5 | ~20 min |
| Dive, 10–13 s | 72 | ~20 | ~24 min |
| Rover, 13–20 s | 168 | ~18 | ~50 min |
| Rise, 20–26 s | 144 | ~22 | ~53 min |
| **All** | **624** | | **~2.5 h** |

Where the time went: in a rover frame, about 3 s went to each sample, about 10 s to denoising, and about 4.5 s was fixed cost. The changes:
- 4 samples instead of 16 (side by side with 8 samples, the difference was invisible);
- adaptive sampling (threshold 0.04);
- OIDN with albedo and normal passes and the **fast** prefilter, about 8 s less per frame;
- fewer bounces (diffuse 2, glossy 2);
- persistent data, so the scene isn't rebuilt every frame.

There are no volumes. The goal card re-uses the last frame (held and darkened), so it costs no render.

### Still weak

- The radiator fins are flat white cards, and in stakes 2 one hides part of Mars. They should be narrower.
- The MOXIE patch reads as a light-blue panel. The label ("MOXIE (inside the rover)") is what explains it. A gentle pulse may help.
- The globe is soft in the fast part of the rise: the 8k mosaic is about 2.6 km a pixel. Motion blur hides most of it.
- The stakes-3 line plays during the dive, with no haze yet.
- QA's verdict is pending. The beat sheet went to QA on Jan 1.

## Full render (Jan 1, v1.3)

- **Output:** `social-mars-v1.mp4`, 1080×1920, 24 fps, 29.79 s, 31 MB. Kept in the scratchpad, not in the repo; it goes to R2 if approved.
- **Frame sheet:** `mars-v1-sheet.jpg` (15 frames, 1.0–28.6 s, taken from the finished MP4).
- **Card numbers:** re-read live right before assembly (Jan 1, 20:05 UTC+1): Humans living on Mars, 0 of 25 solved. They match the card.
- **Render time:** about 2.6 h of CPU over three runs. The first run stopped at the 2 h task limit and resumed from frame 563. The second run was stopped on purpose for the fix below.
- **Fix found in the full render:**
  - **The problem:** the old rise (21.9 s on) swung the camera to look straight down and slid it sideways low over the ground. 22.0–23.4 s was a motion-blurred brown smear, under the payoff line.
  - **The fix:** the camera now pulls straight back from the rover (log-scale distance) and keeps the rover centred until it's a speck, then turns to the planet. The sky now fades 23.6–24.7 s instead of 22.6–23.8 s. Frames from 21.9 s on were re-rendered; frames 1–526 are unchanged.
- **Still weak, seen in the final frames:**
  - **Dive, 11.8–13.5 s:** motion-blurred and plain. "Dioxide." sits over a blank haze.
  - **Jezero pin, about 24.4–25.0 s:** shows as a large white blob while the camera is still close.
  - **MOXIE glow, 18.4–22 s:** a blue patch and a light on the rover's right side. It shows at full size but is faint on a phone. The label "MOXIE (inside the rover)" carries the point.
  - **End frame:** Mars sits slightly left of centre.
